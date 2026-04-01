"""
Batch API 数据模型

定义 Batch 任务相关的数据结构
"""
from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List
from enum import Enum
from datetime import datetime


class BatchStatus(Enum):
    """Batch 任务状态"""
    VALIDATING = "validating"      # 验证中
    FAILED = "failed"              # 失败
    IN_PROGRESS = "in_progress"    # 进行中
    FINALIZING = "finalizing"      # 收尾中
    COMPLETED = "completed"        # 完成
    EXPIRED = "expired"            # 过期
    CANCELLING = "cancelling"      # 取消中
    CANCELLED = "cancelled"        # 已取消


@dataclass
class BatchRequest:
    """
    单个 Batch 请求

    对应 JSONL 文件中的一行
    """
    custom_id: str
    messages: List[Dict[str, str]]
    model: str = "qwen-plus"
    method: str = "POST"
    url: str = "/v1/chat/completions"
    extra_body: Dict[str, Any] = field(default_factory=dict)

    def to_jsonl_dict(self) -> Dict[str, Any]:
        """转换为 JSONL 格式的字典"""
        body = {
            "model": self.model,
            "messages": self.messages,
            **self.extra_body
        }
        return {
            "custom_id": self.custom_id,
            "method": self.method,
            "url": self.url,
            "body": body
        }


@dataclass
class BatchResponse:
    """
    单个 Batch 响应

    对应输出 JSONL 文件中的一行
    """
    id: str
    custom_id: str
    status_code: int
    request_id: str
    body: Dict[str, Any]
    error: Optional[Dict[str, Any]] = None

    @property
    def is_success(self) -> bool:
        """是否成功"""
        return self.status_code == 200 and self.error is None

    @property
    def content(self) -> Optional[str]:
        """获取生成的内容"""
        if self.is_success and self.body:
            choices = self.body.get("choices", [])
            if choices:
                return choices[0].get("message", {}).get("content")
        return None

    @classmethod
    def from_jsonl_dict(cls, data: Dict[str, Any]) -> 'BatchResponse':
        """从 JSONL 格式字典创建"""
        response = data.get("response", {})
        return cls(
            id=data.get("id", ""),
            custom_id=data.get("custom_id", ""),
            status_code=response.get("status_code", 0),
            request_id=response.get("request_id", ""),
            body=response.get("body", {}),
            error=data.get("error")
        )


@dataclass
class BatchJob:
    """
    Batch 任务信息
    """
    id: str
    status: BatchStatus
    input_file_id: str
    output_file_id: Optional[str] = None
    error_file_id: Optional[str] = None
    created_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    request_counts: Dict[str, int] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def is_completed(self) -> bool:
        """任务是否完成"""
        return self.status == BatchStatus.COMPLETED

    @property
    def is_failed(self) -> bool:
        """任务是否失败"""
        return self.status in (BatchStatus.FAILED, BatchStatus.EXPIRED, BatchStatus.CANCELLED)

    @property
    def is_running(self) -> bool:
        """任务是否运行中"""
        return self.status in (BatchStatus.VALIDATING, BatchStatus.IN_PROGRESS, BatchStatus.FINALIZING)

    @property
    def total_requests(self) -> int:
        """总请求数"""
        # 兼容不同 API 返回格式
        return self.request_counts.get("total", 0) or self.request_counts.get("total_count", 0)

    @property
    def completed_requests(self) -> int:
        """已完成请求数"""
        # 兼容不同 API 返回格式
        return self.request_counts.get("completed", 0) or self.request_counts.get("completed_count", 0)

    @property
    def failed_requests(self) -> int:
        """失败请求数"""
        # 兼容不同 API 返回格式
        return self.request_counts.get("failed", 0) or self.request_counts.get("failed_count", 0)

    @classmethod
    def from_api_response(cls, data: Dict[str, Any]) -> 'BatchJob':
        """从 API 响应创建"""
        status_str = data.get("status", "validating")
        try:
            status = BatchStatus(status_str)
        except ValueError:
            status = BatchStatus.VALIDATING

        created_at = None
        if data.get("created_at"):
            created_at = datetime.fromtimestamp(data["created_at"])

        completed_at = None
        if data.get("completed_at"):
            completed_at = datetime.fromtimestamp(data["completed_at"])

        return cls(
            id=data.get("id", ""),
            status=status,
            input_file_id=data.get("input_file_id", ""),
            output_file_id=data.get("output_file_id"),
            error_file_id=data.get("error_file_id"),
            created_at=created_at,
            completed_at=completed_at,
            request_counts=data.get("request_counts", {}),
            metadata=data.get("metadata", {})
        )
