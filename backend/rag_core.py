"""
核心RAG逻辑 - 完全自定义实现
不依赖LangChain等框架，手动实现检索和生成流程
"""
import os
import pickle
import numpy as np
from typing import List, Tuple, Optional
from sentence_transformers import SentenceTransformer
import faiss
from docx import Document
from openai import OpenAI
from .models import DocumentChunk


class RAGCore:
    """RAG核心类 - 自定义实现所有核心逻辑"""
    
    def __init__(self, 
                 embedding_model_name: str = "all-MiniLM-L6-v2",
                 chunk_size: int = 500,
                 chunk_overlap: int = 50,
                 openai_api_key: Optional[str] = None):
        """
        初始化RAG核心
        
        Args:
            embedding_model_name: 嵌入模型名称
            chunk_size: 文本分块大小（字符数）
            chunk_overlap: 分块重叠大小（字符数）
            openai_api_key: OpenAI API密钥
        """
        self.embedding_model_name = embedding_model_name
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        
        # 初始化嵌入模型（使用基础库，但检索逻辑自实现）
        print(f"正在加载嵌入模型: {embedding_model_name}...")
        self.embedding_model = SentenceTransformer(embedding_model_name)
        self.embedding_dim = self.embedding_model.get_sentence_embedding_dimension()
        
        # 初始化向量索引（使用FAISS作为存储，但检索逻辑自定义）
        self.index = None
        self.chunks: List[DocumentChunk] = []
        self.chunk_vectors = None
        
        # 配置OpenAI API客户端
        api_key = openai_api_key or os.getenv("OPENAI_API_KEY")
        if api_key:
            self.openai_client = OpenAI(api_key=api_key)
        else:
            self.openai_client = None
            print("警告: 未设置OpenAI API密钥，生成功能将不可用")
        
        # 向量存储目录
        self.vector_store_dir = "vector_store"
        os.makedirs(self.vector_store_dir, exist_ok=True)
    
    def parse_docx(self, file_path: str) -> str:
        """
        解析Word文档，提取纯文本
        
        Args:
            file_path: 文档路径
            
        Returns:
            提取的文本内容
        """
        abs_path = os.path.abspath(file_path)
        if not os.path.exists(abs_path):
            raise FileNotFoundError(f"文件不存在: {abs_path}")

        try:
            doc = Document(abs_path)
            paragraphs = []
            for para in doc.paragraphs:
                if para.text.strip():
                    paragraphs.append(para.text.strip())
            return "\n".join(paragraphs)
        except Exception as e:
            raise Exception(f"文档解析失败: {str(e)}")
    
    def chunk_text(self, text: str) -> List[str]:
        """
        自定义文本分块逻辑
        按固定大小和重叠窗口切分文本
        
        Args:
            text: 原始文本
            
        Returns:
            文本块列表
        """
        if not text:
            return []
        
        chunks = []
        start = 0
        text_length = len(text)
        
        while start < text_length:
            # 计算当前块的结束位置
            end = min(start + self.chunk_size, text_length)
            
            # 提取当前块
            chunk = text[start:end]
            
            # 尝试在句号、换行符等位置截断，使分块更自然
            if end < text_length:
                # 向后查找句号、问号、感叹号或换行符
                for i in range(end - 1, max(start, end - 100), -1):
                    if text[i] in ['。', '.', '！', '!', '？', '?', '\n']:
                        chunk = text[start:i+1]
                        end = i + 1
                        break
            
            if chunk.strip():
                chunks.append(chunk.strip())
            
            # 计算下一个块的起始位置（考虑重叠）
            start = end - self.chunk_overlap
            if start >= text_length:
                break
        
        return chunks
    
    def embed_texts(self, texts: List[str]) -> np.ndarray:
        """
        将文本列表转换为向量嵌入
        
        Args:
            texts: 文本列表
            
        Returns:
            向量矩阵 (n_samples, embedding_dim)
        """
        if not texts:
            return np.array([])
        
        # 使用sentence-transformers生成嵌入
        embeddings = self.embedding_model.encode(
            texts,
            convert_to_numpy=True,
            show_progress_bar=False
        )
        return embeddings
    
    def build_index(self, chunks: List[str], metadata: Optional[List[dict]] = None) -> None:
        """
        构建向量索引（自定义实现）
        
        Args:
            chunks: 文本块列表
            metadata: 可选的元数据列表
        """
        if not chunks:
            raise ValueError("文本块列表不能为空")
        
        # 生成向量嵌入
        print(f"正在为 {len(chunks)} 个文本块生成向量嵌入...")
        vectors = self.embed_texts(chunks)
        
        # 创建FAISS索引（使用L2距离，后续转换为余弦相似度）
        dimension = vectors.shape[1]
        self.index = faiss.IndexFlatL2(dimension)
        
        # 归一化向量以支持余弦相似度（L2归一化后，L2距离等价于余弦距离）
        faiss.normalize_L2(vectors)
        self.index.add(vectors.astype('float32'))
        
        # 存储文档块和向量
        self.chunks = [
            DocumentChunk(
                text=chunk,
                chunk_id=i,
                metadata=metadata[i] if metadata and i < len(metadata) else {}
            )
            for i, chunk in enumerate(chunks)
        ]
        self.chunk_vectors = vectors
        
        print(f"索引构建完成，共 {len(self.chunks)} 个文档块")
    
    def retrieve(self, query: str, top_k: int = 3) -> List[Tuple[DocumentChunk, float]]:
        """
        自定义检索逻辑：向量化查询，计算相似度，返回最相关的文档块
        
        Args:
            query: 查询文本
            top_k: 返回的文档块数量
            
        Returns:
            (文档块, 相似度分数) 的列表，按相似度降序排列
        """
        if self.index is None or len(self.chunks) == 0:
            return []
        
        # 将查询转换为向量
        query_vector = self.embed_texts([query])[0]
        query_vector = query_vector.reshape(1, -1).astype('float32')
        
        # 归一化查询向量
        faiss.normalize_L2(query_vector)
        
        # 使用FAISS搜索（返回L2距离）
        distances, indices = self.index.search(query_vector, min(top_k, len(self.chunks)))
        
        # 将L2距离转换为相似度分数（余弦相似度 = 1 - 归一化L2距离/2）
        # 由于向量已归一化，L2距离范围是[0, 2]，余弦相似度范围是[-1, 1]
        # 对于归一化向量：cosine_sim = 1 - (L2_distance^2) / 2
        results = []
        for i, (distance, idx) in enumerate(zip(distances[0], indices[0])):
            if idx < len(self.chunks):
                # 计算余弦相似度
                cosine_similarity = 1 - (distance ** 2) / 2
                results.append((self.chunks[idx], float(cosine_similarity)))
        
        # 按相似度降序排列
        results.sort(key=lambda x: x[1], reverse=True)
        return results
    
    def generate_answer(self, query: str, retrieved_chunks: List[DocumentChunk]) -> str:
        """
        自定义生成逻辑：整合检索结果，构建prompt，调用大模型API
        
        Args:
            query: 用户查询
            retrieved_chunks: 检索到的文档块列表
            
        Returns:
            AI生成的回答
        """
        if not self.openai_client:
            return "错误: 未配置OpenAI API密钥，无法生成回答。"
        
        # 自定义prompt构建（这是RAG的核心部分）
        context = "\n\n".join([
            f"[文档片段 {i+1}]:\n{chunk.text}"
            for i, chunk in enumerate(retrieved_chunks)
        ])
        
        prompt = f"""基于以下文档内容回答用户的问题。如果文档中没有相关信息，请说明无法从文档中找到答案。

文档内容：
{context}

用户问题：{query}

请基于上述文档内容，用中文简洁准确地回答用户的问题："""
        
        try:
            # 调用OpenAI API（使用基础库，但整个RAG流程是自实现的）
            response = self.openai_client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "你是一个基于文档内容回答问题的助手。请只基于提供的文档内容回答问题，不要编造信息。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=1000
            )
            
            answer = response.choices[0].message.content.strip()
            return answer
        except Exception as e:
            return f"生成回答时出错: {str(e)}"
    
    def query(self, query_text: str, top_k: int = 3) -> Tuple[str, List[DocumentChunk]]:
        """
        完整的RAG查询流程：检索 + 生成
        
        Args:
            query_text: 查询文本
            top_k: 检索的文档块数量
            
        Returns:
            (生成的回答, 检索到的文档块列表)
        """
        # 步骤1: 检索相关文档块（自定义实现）
        retrieved = self.retrieve(query_text, top_k)
        retrieved_chunks = [chunk for chunk, score in retrieved]
        
        if not retrieved_chunks:
            return "抱歉，知识库中还没有文档，请先上传文档。", []
        
        # 步骤2: 生成回答（自定义实现）
        answer = self.generate_answer(query_text, retrieved_chunks)
        
        return answer, retrieved_chunks
    
    def save_index(self, filename: str = "rag_index.pkl") -> None:
        """保存索引到文件"""
        index_path = os.path.join(self.vector_store_dir, filename)
        data = {
            'chunks': self.chunks,
            'chunk_vectors': self.chunk_vectors,
            'embedding_dim': self.embedding_dim,
            'chunk_size': self.chunk_size,
            'chunk_overlap': self.chunk_overlap
        }
        with open(index_path, 'wb') as f:
            pickle.dump(data, f)
        
        # 保存FAISS索引
        faiss_path = os.path.join(self.vector_store_dir, "faiss_index.bin")
        faiss.write_index(self.index, faiss_path)
        print(f"索引已保存到 {index_path}")
    
    def load_index(self, filename: str = "rag_index.pkl") -> bool:
        """从文件加载索引"""
        index_path = os.path.join(self.vector_store_dir, filename)
        faiss_path = os.path.join(self.vector_store_dir, "faiss_index.bin")
        
        if not os.path.exists(index_path) or not os.path.exists(faiss_path):
            return False
        
        try:
            with open(index_path, 'rb') as f:
                data = pickle.load(f)
            
            self.chunks = data['chunks']
            self.chunk_vectors = data['chunk_vectors']
            self.embedding_dim = data['embedding_dim']
            self.chunk_size = data.get('chunk_size', 500)
            self.chunk_overlap = data.get('chunk_overlap', 50)
            
            # 重建FAISS索引
            dimension = self.chunk_vectors.shape[1]
            self.index = faiss.IndexFlatL2(dimension)
            faiss.normalize_L2(self.chunk_vectors.astype('float32'))
            self.index.add(self.chunk_vectors.astype('float32'))
            
            print(f"索引已从 {index_path} 加载，共 {len(self.chunks)} 个文档块")
            return True
        except Exception as e:
            print(f"加载索引失败: {str(e)}")
            return False

