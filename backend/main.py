"""
FastAPI后端主应用
"""
import os
import shutil
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from .rag_core import RAGCore
from .models import QueryRequest, QueryResponse, UploadResponse, DocumentChunk

# 创建FastAPI应用
app = FastAPI(title="RAG知识库系统", version="1.0.0")

# 配置CORS，允许前端访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应限制具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 初始化RAG核心
# 可以从环境变量或配置文件读取API密钥
rag = RAGCore(
    embedding_model_name="all-MiniLM-L6-v2",
    chunk_size=500,
    chunk_overlap=50,
    openai_api_key=os.getenv("OPENAI_API_KEY")

)

# 创建必要的目录
os.makedirs("uploads", exist_ok=True)
os.makedirs("vector_store", exist_ok=True)

# 尝试加载已有索引
rag.load_index()


@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "RAG知识库系统API",
        "status": "running",
        "chunks_count": len(rag.chunks)
    }


@app.post("/upload", response_model=UploadResponse)
async def upload_document(file: UploadFile = File(...)):
    """
    上传Word文档并构建索引
    """
    # 检查文件类型
    if not file.filename.endswith('.docx'):
        raise HTTPException(status_code=400, detail="只支持.docx格式的Word文档")
    
    try:
        # 保存上传的文件
        file_path = os.path.join("uploads", file.filename)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # 解析文档
        print(f"正在解析文档: {file.filename}")
        text = rag.parse_docx(file_path)
        
        if not text.strip():
            raise HTTPException(status_code=400, detail="文档内容为空，请检查文档格式")
        
        # 文本分块
        print("正在分块文本...")
        chunks = rag.chunk_text(text)
        
        if not chunks:
            raise HTTPException(status_code=400, detail="文档分块失败")
        
        # 构建索引（会覆盖已有索引）
        print("正在构建向量索引...")
        metadata = [{"filename": file.filename, "chunk_index": i} for i in range(len(chunks))]
        rag.build_index(chunks, metadata)
        
        # 保存索引
        rag.save_index()
        
        return UploadResponse(
            message="文档上传并索引成功",
            chunks_count=len(chunks),
            filename=file.filename
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"处理文档时出错: {str(e)}")


@app.post("/query", response_model=QueryResponse)
async def query_knowledge_base(request: QueryRequest):
    """
    查询知识库
    """
    if len(rag.chunks) == 0:
        raise HTTPException(status_code=400, detail="知识库为空，请先上传文档")
    
    try:
        # 执行RAG查询
        answer, retrieved_chunks = rag.query(request.query, top_k=request.top_k)
        
        return QueryResponse(
            answer=answer,
            retrieved_chunks=retrieved_chunks,
            query=request.query
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"查询时出错: {str(e)}")


@app.get("/status")
async def get_status():
    """获取系统状态"""
    return {
        "chunks_count": len(rag.chunks),
        "index_built": rag.index is not None,
        "embedding_model": rag.embedding_model_name
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

