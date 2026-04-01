"""
Batch API 客户端

负责与阿里云百炼 Batch API 交互
"""
import json
import time
import logging
from pathlib import Path
from typing import Dict, Any, Optional, List, Union, Iterator
from datetime import datetime

from openai import OpenAI

from .models import BatchJob, BatchRequest, BatchResponse, BatchStatus
from ..config.loader import ConfigLoader

logger = logging.getLogger(__name__)


class BatchClient:
    """
    阿里云百炼 Batch API 客户端

    支持 OpenAI 兼容的 Batch 接口，成本仅为实时调用的 50%

    使用示例:
        # 初始化客户端
        client = BatchClient()

        # 准备请求
        requests = [
            BatchRequest(
                custom_id="1",
                messages=[{"role": "user", "content": "Hello"}],
                model="qwen-plus"
            ),
            ...
        ]

        # 提交任务并等待完成
        responses = client.submit_and_wait(requests)

        # 或分步操作
        job = client.submit(requests)
        job = client.wait_for_completion(job.id)
        responses = client.get_results(job)
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        provider: str = "dashcode",
        config_dir: Optional[Path] = None
    ):
        """
        初始化 BatchClient

        Args:
            api_key: API 密钥，默认从配置加载
            base_url: API 基础 URL，默认从配置加载
            provider: 提供商名称
            config_dir: 配置目录
        """
        if api_key is None or base_url is None:
            key_config = ConfigLoader.key(provider, config_dir)
            api_key = api_key or key_config.api_key
            base_url = base_url or key_config.base_url

        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self._temp_files: List[Path] = []

    # ========== 文件操作 ==========

    def upload_file(self, file_path: Union[str, Path]) -> str:
        """
        上传 JSONL 文件

        Args:
            file_path: JSONL 文件路径

        Returns:
            str: 上传后的文件 ID
        """
        file_path = Path(file_path)
        logger.info(f"上传文件: {file_path}")

        file_obj = self.client.files.create(
            file=file_path,
            purpose="batch"
        )

        logger.info(f"文件上传成功: {file_obj.id}")
        return file_obj.id

    def download_file(self, file_id: str, output_path: Optional[Path] = None) -> str:
        """
        下载文件内容

        Args:
            file_id: 文件 ID
            output_path: 输出路径，如果提供则保存到文件

        Returns:
            str: 文件内容
        """
        logger.info(f"下载文件: {file_id}")
        content = self.client.files.content(file_id).text

        if output_path:
            output_path = Path(output_path)
            output_path.write_text(content, encoding='utf-8')
            logger.info(f"文件已保存: {output_path}")

        return content

    def delete_file(self, file_id: str) -> bool:
        """
        删除文件

        Args:
            file_id: 文件 ID

        Returns:
            bool: 是否成功
        """
        try:
            self.client.files.delete(file_id)
            logger.info(f"文件已删除: {file_id}")
            return True
        except Exception as e:
            logger.warning(f"删除文件失败: {file_id}, {e}")
            return False

    # ========== Batch 任务操作 ==========

    def create_batch(
        self,
        input_file_id: str,
        endpoint: str = "/v1/chat/completions",
        completion_window: str = "24h",
        metadata: Optional[Dict[str, str]] = None
    ) -> BatchJob:
        """
        创建 Batch 任务

        Args:
            input_file_id: 输入文件 ID
            endpoint: API 端点
            completion_window: 完成窗口
            metadata: 元数据

        Returns:
            BatchJob: 任务信息
        """
        logger.info(f"创建 Batch 任务: input_file_id={input_file_id}")

        batch = self.client.batches.create(
            input_file_id=input_file_id,
            endpoint=endpoint,
            completion_window=completion_window,
            metadata=metadata or {}
        )

        job = BatchJob.from_api_response(batch.model_dump())
        logger.info(f"Batch 任务已创建: {job.id}, 状态: {job.status.value}")
        return job

    def get_batch(self, batch_id: str) -> BatchJob:
        """
        获取 Batch 任务状态

        Args:
            batch_id: 任务 ID

        Returns:
            BatchJob: 任务信息
        """
        batch = self.client.batches.retrieve(batch_id)
        return BatchJob.from_api_response(batch.model_dump())

    def cancel_batch(self, batch_id: str) -> BatchJob:
        """
        取消 Batch 任务

        Args:
            batch_id: 任务 ID

        Returns:
            BatchJob: 任务信息
        """
        logger.info(f"取消 Batch 任务: {batch_id}")
        batch = self.client.batches.cancel(batch_id)
        return BatchJob.from_api_response(batch.model_dump())

    def list_batches(self, limit: int = 20) -> List[BatchJob]:
        """
        列出 Batch 任务

        Args:
            limit: 最大数量

        Returns:
            List[BatchJob]: 任务列表
        """
        batches = self.client.batches.list(limit=limit)
        return [BatchJob.from_api_response(b.model_dump()) for b in batches.data]

    # ========== 高级操作 ==========

    def submit(
        self,
        requests: List[BatchRequest],
        model: str = "qwen-plus",
        endpoint: str = "/v1/chat/completions",
        metadata: Optional[Dict[str, str]] = None
    ) -> BatchJob:
        """
        提交 Batch 任务

        Args:
            requests: 请求列表
            model: 模型名称（会覆盖请求中的 model）
            endpoint: API 端点
            metadata: 元数据

        Returns:
            BatchJob: 任务信息
        """
        # 1. 创建临时 JSONL 文件
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        temp_file = Path(f"/tmp/batch_input_{timestamp}.jsonl")

        with open(temp_file, 'w', encoding='utf-8') as f:
            for req in requests:
                req.model = model  # 确保模型一致
                line = json.dumps(req.to_jsonl_dict(), ensure_ascii=False)
                f.write(line + '\n')

        self._temp_files.append(temp_file)
        logger.info(f"创建临时文件: {temp_file}, 请求数: {len(requests)}")

        # 2. 上传文件
        file_id = self.upload_file(temp_file)

        # 3. 创建 Batch 任务
        job = self.create_batch(
            input_file_id=file_id,
            endpoint=endpoint,
            metadata=metadata
        )

        return job

    def wait_for_completion(
        self,
        batch_id: str,
        poll_interval: float = 30.0,
        timeout: Optional[float] = None,
        progress_callback: Optional[callable] = None
    ) -> BatchJob:
        """
        等待 Batch 任务完成

        Args:
            batch_id: 任务 ID
            poll_interval: 轮询间隔（秒）
            timeout: 超时时间（秒），None 表示无限等待
            progress_callback: 进度回调函数，接收 BatchJob 参数

        Returns:
            BatchJob: 完成后的任务信息

        Raises:
            TimeoutError: 超时
            RuntimeError: 任务失败
        """
        start_time = time.time()
        logger.info(f"等待 Batch 任务完成: {batch_id}")

        while True:
            job = self.get_batch(batch_id)

            if progress_callback:
                progress_callback(job)

            if job.is_completed:
                logger.info(f"Batch 任务完成: {batch_id}")
                return job

            if job.is_failed:
                raise RuntimeError(f"Batch 任务失败: {batch_id}, 状态: {job.status.value}")

            # 检查超时
            if timeout and (time.time() - start_time) > timeout:
                raise TimeoutError(f"Batch 任务超时: {batch_id}")

            # 打印进度
            completed = job.completed_requests
            total = job.total_requests

            # 调试: 显示原始 request_counts
            if not total:
                logger.debug(f"request_counts 原始数据: {job.request_counts}")

            if total > 0:
                progress = completed / total * 100
                logger.info(f"进度: {completed}/{total} ({progress:.1f}%), 状态: {job.status.value}")
            else:
                logger.info(f"等待中... 状态: {job.status.value}, request_counts: {job.request_counts}")

            time.sleep(poll_interval)

    def get_results(self, job: BatchJob) -> Iterator[BatchResponse]:
        """
        获取 Batch 任务结果

        Args:
            job: 任务信息

        Yields:
            BatchResponse: 响应结果
        """
        if not job.output_file_id:
            logger.warning(f"任务 {job.id} 没有输出文件")
            return

        content = self.download_file(job.output_file_id)

        for line in content.strip().split('\n'):
            if line:
                data = json.loads(line)
                yield BatchResponse.from_jsonl_dict(data)

    def get_errors(self, job: BatchJob) -> Iterator[BatchResponse]:
        """
        获取 Batch 任务错误

        Args:
            job: 任务信息

        Yields:
            BatchResponse: 错误响应
        """
        if not job.error_file_id:
            return

        content = self.download_file(job.error_file_id)

        for line in content.strip().split('\n'):
            if line:
                data = json.loads(line)
                yield BatchResponse.from_jsonl_dict(data)

    def submit_and_wait(
        self,
        requests: List[BatchRequest],
        model: str = "qwen-plus",
        poll_interval: float = 30.0,
        timeout: Optional[float] = None,
        progress_callback: Optional[callable] = None
    ) -> List[BatchResponse]:
        """
        提交任务并等待完成，返回所有结果

        Args:
            requests: 请求列表
            model: 模型名称
            poll_interval: 轮询间隔
            timeout: 超时时间
            progress_callback: 进度回调

        Returns:
            List[BatchResponse]: 所有响应结果
        """
        job = self.submit(requests, model=model)
        job = self.wait_for_completion(
            job.id,
            poll_interval=poll_interval,
            timeout=timeout,
            progress_callback=progress_callback
        )
        return list(self.get_results(job))

    # ========== 清理 ==========

    def cleanup(self):
        """清理临时文件"""
        for temp_file in self._temp_files:
            try:
                if temp_file.exists():
                    temp_file.unlink()
                    logger.debug(f"已删除临时文件: {temp_file}")
            except Exception as e:
                logger.warning(f"删除临时文件失败: {temp_file}, {e}")
        self._temp_files.clear()

    def __del__(self):
        self.cleanup()
