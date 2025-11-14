"""
数据模型定义
"""
from pydantic import BaseModel
from typing import List, Optional


class DocumentChunk(BaseModel):
    """文档块模型"""
    text: str
    chunk_id: int
    metadata: Optional[dict] = None


class QueryRequest(BaseModel):
    """查询请求模型"""
    query: str
    top_k: int = 3  # 检索的文档块数量


class QueryResponse(BaseModel):
    """查询响应模型"""
    answer: str
    retrieved_chunks: List[DocumentChunk]
    query: str


class UploadResponse(BaseModel):
    """上传响应模型"""
    message: str
    chunks_count: int
    filename: str

