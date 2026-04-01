"""
Batch 任务管理器

提供高级的批量任务管理功能，与 Prompty 和 Generator 集成
"""
import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional, List, Union, Callable
from datetime import datetime

from .client import BatchClient
from .models import BatchRequest, BatchResponse, BatchJob
from ..prompty import PromptyLoader

logger = logging.getLogger(__name__)


class BatchJobManager:
    """
    Batch 任务管理器

    提供高级的批量任务管理功能:
    - 与 Prompty 集成，自动渲染消息
    - 支持大规模数据集处理
    - 自动分片（超过 50000 条时）
    - 结果解析和保存

    使用示例:
        # 初始化管理器
        manager = BatchJobManager()

        # 使用 Prompty 生成批量任务
        loader = PromptyLoader.from_file("prompts/task.prompty")
        dataset = [{"question": "Q1", "context": "C1"}, ...]

        # 提交并等待完成
        results = manager.process_with_prompty(
            prompty_loader=loader,
            dataset=dataset,
            output_dir=Path("output")
        )
    """

    # 单文件最大请求数
    MAX_REQUESTS_PER_FILE = 50000

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        provider: str = "dashcode"
    ):
        """
        初始化 BatchJobManager

        Args:
            api_key: API 密钥
            base_url: API 基础 URL
            provider: 提供商名称
        """
        self.client = BatchClient(
            api_key=api_key,
            base_url=base_url,
            provider=provider
        )

    def create_requests_from_prompty(
        self,
        prompty_loader: PromptyLoader,
        dataset: List[Dict[str, Any]],
        model: str = "qwen-plus",
        id_field: str = "id"
    ) -> List[BatchRequest]:
        """
        使用 Prompty 从数据集创建批量请求

        Args:
            prompty_loader: Prompty 加载器
            dataset: 数据集列表
            model: 模型名称
            id_field: ID 字段名

        Returns:
            List[BatchRequest]: 请求列表
        """
        requests = []

        for i, sample in enumerate(dataset):
            # 生成 custom_id
            custom_id = str(sample.get(id_field, f"sample_{i}"))

            # 渲染消息
            try:
                messages = prompty_loader.render(**sample)
            except Exception as e:
                logger.warning(f"渲染样本 {custom_id} 失败: {e}")
                continue

            # 创建请求
            request = BatchRequest(
                custom_id=custom_id,
                messages=messages,
                model=model
            )
            requests.append(request)

        logger.info(f"创建了 {len(requests)} 个请求")
        return requests

    def create_requests_from_messages(
        self,
        messages_list: List[Dict[str, Any]],
        model: str = "qwen-plus"
    ) -> List[BatchRequest]:
        """
        从消息列表创建批量请求

        Args:
            messages_list: 消息列表，每个元素包含 "id" 和 "messages"
            model: 模型名称

        Returns:
            List[BatchRequest]: 请求列表
        """
        requests = []

        for i, item in enumerate(messages_list):
            custom_id = str(item.get("id", f"msg_{i}"))
            messages = item.get("messages", [])

            if not messages:
                logger.warning(f"样本 {custom_id} 没有消息")
                continue

            request = BatchRequest(
                custom_id=custom_id,
                messages=messages,
                model=model
            )
            requests.append(request)

        return requests

    def process_with_prompty(
        self,
        prompty_loader: PromptyLoader,
        dataset: List[Dict[str, Any]],
        output_dir: Path,
        model: str = "qwen-plus",
        id_field: str = "id",
        poll_interval: float = 30.0,
        timeout: Optional[float] = None,
        progress_callback: Optional[Callable[[BatchJob], None]] = None,
        save_intermediate: bool = True
    ) -> Dict[str, Any]:
        """
        使用 Prompty 处理数据集

        Args:
            prompty_loader: Prompty 加载器
            dataset: 数据集列表
            output_dir: 输出目录
            model: 模型名称
            id_field: ID 字段名
            poll_interval: 轮询间隔
            timeout: 超时时间
            progress_callback: 进度回调
            save_intermediate: 是否保存中间结果

        Returns:
            Dict[str, Any]: 处理结果
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        task_name = prompty_loader.name or "batch_task"

        # 1. 创建请求
        requests = self.create_requests_from_prompty(
            prompty_loader=prompty_loader,
            dataset=dataset,
            model=model,
            id_field=id_field
        )

        if not requests:
            logger.error("没有有效的请求")
            return {"success": False, "error": "No valid requests"}

        # 2. 分片处理（如果需要）
        all_responses = []
        all_jobs = []

        for batch_idx, batch_requests in enumerate(self._chunk_requests(requests)):
            logger.info(f"处理批次 {batch_idx + 1}, 请求数: {len(batch_requests)}")

            # 提交任务
            job = self.client.submit(batch_requests, model=model)
            all_jobs.append(job)

            # 保存任务信息
            if save_intermediate:
                job_info_path = output_dir / f"{task_name}_{timestamp}_batch{batch_idx}_job.json"
                self._save_job_info(job, job_info_path)

            # 等待完成
            try:
                job = self.client.wait_for_completion(
                    job.id,
                    poll_interval=poll_interval,
                    timeout=timeout,
                    progress_callback=progress_callback
                )
            except Exception as e:
                logger.error(f"批次 {batch_idx + 1} 失败: {e}")
                continue

            # 获取结果
            responses = list(self.client.get_results(job))
            all_responses.extend(responses)

            # 保存中间结果
            if save_intermediate:
                batch_output_path = output_dir / f"{task_name}_{timestamp}_batch{batch_idx}_results.jsonl"
                self._save_responses(responses, batch_output_path)

        # 3. 汇总结果
        result = self._aggregate_results(
            responses=all_responses,
            jobs=all_jobs,
            dataset=dataset,
            id_field=id_field
        )

        # 4. 保存最终结果
        final_output_path = output_dir / f"{task_name}_{timestamp}_final.json"
        self._save_final_result(result, final_output_path)

        logger.info(f"处理完成: {len(all_responses)} 个响应, 输出: {final_output_path}")
        return result

    def process_requests(
        self,
        requests: List[BatchRequest],
        output_dir: Path,
        task_name: str = "batch_task",
        model: str = "qwen-plus",
        poll_interval: float = 30.0,
        timeout: Optional[float] = None,
        progress_callback: Optional[Callable[[BatchJob], None]] = None
    ) -> Dict[str, Any]:
        """
        处理请求列表

        Args:
            requests: 请求列表
            output_dir: 输出目录
            task_name: 任务名称
            model: 模型名称
            poll_interval: 轮询间隔
            timeout: 超时时间
            progress_callback: 进度回调

        Returns:
            Dict[str, Any]: 处理结果
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        all_responses = []
        all_jobs = []

        for batch_idx, batch_requests in enumerate(self._chunk_requests(requests)):
            logger.info(f"处理批次 {batch_idx + 1}, 请求数: {len(batch_requests)}")

            job = self.client.submit(batch_requests, model=model)
            all_jobs.append(job)

            try:
                job = self.client.wait_for_completion(
                    job.id,
                    poll_interval=poll_interval,
                    timeout=timeout,
                    progress_callback=progress_callback
                )
            except Exception as e:
                logger.error(f"批次 {batch_idx + 1} 失败: {e}")
                continue

            responses = list(self.client.get_results(job))
            all_responses.extend(responses)

        result = {
            "task_name": task_name,
            "timestamp": timestamp,
            "total_requests": len(requests),
            "total_responses": len(all_responses),
            "success_count": sum(1 for r in all_responses if r.is_success),
            "failed_count": sum(1 for r in all_responses if not r.is_success),
            "jobs": [{"id": j.id, "status": j.status.value} for j in all_jobs],
            "responses": [self._response_to_dict(r) for r in all_responses]
        }

        final_output_path = output_dir / f"{task_name}_{timestamp}_results.json"
        with open(final_output_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)

        return result

    def _chunk_requests(self, requests: List[BatchRequest]) -> List[List[BatchRequest]]:
        """将请求分成多个批次"""
        for i in range(0, len(requests), self.MAX_REQUESTS_PER_FILE):
            yield requests[i:i + self.MAX_REQUESTS_PER_FILE]

    def _aggregate_results(
        self,
        responses: List[BatchResponse],
        jobs: List[BatchJob],
        dataset: List[Dict[str, Any]],
        id_field: str
    ) -> Dict[str, Any]:
        """汇总结果"""
        # 创建 ID 到响应的映射
        response_map = {r.custom_id: r for r in responses}

        # 创建 ID 到源数据的映射
        source_map = {str(d.get(id_field, f"sample_{i}")): d for i, d in enumerate(dataset)}

        # 组装结果
        results = []
        success_count = 0
        failed_count = 0

        for custom_id, response in response_map.items():
            source_data = source_map.get(custom_id, {})

            if response.is_success:
                success_count += 1
                results.append({
                    "id": custom_id,
                    "source_data": source_data,
                    "response": response.content,
                    "success": True
                })
            else:
                failed_count += 1
                results.append({
                    "id": custom_id,
                    "source_data": source_data,
                    "error": response.error,
                    "success": False
                })

        return {
            "success": True,
            "total_requests": len(dataset),
            "total_responses": len(responses),
            "success_count": success_count,
            "failed_count": failed_count,
            "success_rate": success_count / len(responses) * 100 if responses else 0,
            "jobs": [{"id": j.id, "status": j.status.value} for j in jobs],
            "results": results
        }

    def _save_job_info(self, job: BatchJob, path: Path):
        """保存任务信息"""
        info = {
            "id": job.id,
            "status": job.status.value,
            "input_file_id": job.input_file_id,
            "created_at": job.created_at.isoformat() if job.created_at else None
        }
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(info, f, ensure_ascii=False, indent=2)

    def _save_responses(self, responses: List[BatchResponse], path: Path):
        """保存响应到 JSONL"""
        with open(path, 'w', encoding='utf-8') as f:
            for r in responses:
                line = json.dumps(self._response_to_dict(r), ensure_ascii=False)
                f.write(line + '\n')

    def _save_final_result(self, result: Dict[str, Any], path: Path):
        """保存最终结果"""
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)

    def _response_to_dict(self, response: BatchResponse) -> Dict[str, Any]:
        """转换响应为字典"""
        return {
            "id": response.id,
            "custom_id": response.custom_id,
            "status_code": response.status_code,
            "content": response.content,
            "is_success": response.is_success,
            "error": response.error
        }

    def cleanup(self):
        """清理资源"""
        self.client.cleanup()
