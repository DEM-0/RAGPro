# 实现说明

## 核心设计原则

本项目**完全自定义实现**了RAG（Retrieval-Augmented Generation）的核心流程，**不依赖**LangChain、Haystack等现成的RAG框架。虽然使用了基础库（如sentence-transformers、FAISS），但所有的检索逻辑、生成流程和RAG整合都是手动实现的。

## 自定义实现的关键部分

### 1. 文档处理（`rag_core.py` - `parse_docx`）

- **自定义实现**：手动使用python-docx解析Word文档
- **文本提取**：遍历段落，提取纯文本，忽略复杂格式
- **无框架依赖**：不使用任何文档处理框架的高级功能

```python
def parse_docx(self, file_path: str) -> str:
    doc = Document(file_path)
    paragraphs = []
    for para in doc.paragraphs:
        if para.text.strip():
            paragraphs.append(para.text.strip())
    return "\n".join(paragraphs)
```

### 2. 文本分块（`rag_core.py` - `chunk_text`）

- **自定义分块逻辑**：手动实现固定大小+重叠窗口的分块策略
- **智能截断**：在句号、问号等位置截断，使分块更自然
- **完全自实现**：不依赖任何分块库

```python
def chunk_text(self, text: str) -> List[str]:
    # 手动实现分块逻辑
    chunks = []
    start = 0
    while start < text_length:
        # 自定义分块和重叠逻辑
        ...
```

### 3. 向量嵌入（`rag_core.py` - `embed_texts`）

- **使用基础库**：使用sentence-transformers生成嵌入向量
- **但检索逻辑自实现**：虽然使用库生成向量，但相似度计算和检索完全自定义

### 4. 向量检索（`rag_core.py` - `retrieve`）

- **自定义检索流程**：
  1. 手动将查询向量化
  2. 手动归一化向量（支持余弦相似度）
  3. 使用FAISS加速搜索，但检索逻辑和相似度计算自定义
  4. 手动将L2距离转换为余弦相似度
  5. 手动排序和筛选结果

```python
def retrieve(self, query: str, top_k: int = 3):
    # 1. 手动向量化查询
    query_vector = self.embed_texts([query])[0]
    
    # 2. 手动归一化
    faiss.normalize_L2(query_vector)
    
    # 3. 使用FAISS搜索（但逻辑自定义）
    distances, indices = self.index.search(...)
    
    # 4. 手动计算余弦相似度
    cosine_similarity = 1 - (distance ** 2) / 2
    
    # 5. 手动排序和返回
    results.sort(key=lambda x: x[1], reverse=True)
```

### 5. Prompt构建（`rag_core.py` - `generate_answer`）

- **自定义prompt模板**：手动构建包含检索结果的prompt
- **完全自实现**：不依赖任何prompt管理库
- **RAG核心逻辑**：这是RAG的关键 - 如何整合检索结果和用户查询

```python
def generate_answer(self, query: str, retrieved_chunks: List[DocumentChunk]):
    # 手动构建prompt
    context = "\n\n".join([
        f"[文档片段 {i+1}]:\n{chunk.text}"
        for i, chunk in enumerate(retrieved_chunks)
    ])
    
    prompt = f"""基于以下文档内容回答用户的问题...
    {context}
    用户问题：{query}
    ..."""
```

### 6. 完整RAG流程（`rag_core.py` - `query`）

- **手动整合检索和生成**：
  1. 调用自定义的`retrieve`方法
  2. 调用自定义的`generate_answer`方法
  3. 返回结果

```python
def query(self, query_text: str, top_k: int = 3):
    # 步骤1: 自定义检索
    retrieved = self.retrieve(query_text, top_k)
    
    # 步骤2: 自定义生成
    answer = self.generate_answer(query_text, retrieved_chunks)
    
    return answer, retrieved_chunks
```

## 与框架实现的区别

### ❌ 不使用LangChain的方式：
```python
# LangChain会自动处理所有流程
from langchain.vectorstores import FAISS
from langchain.chains import RetrievalQA

# 一行代码完成RAG
qa_chain = RetrievalQA.from_chain_type(...)
```

### ✅ 我们的自定义方式：
```python
# 手动实现每个步骤
rag = RAGCore()
rag.build_index(chunks)  # 手动构建索引
answer, chunks = rag.query(query)  # 手动执行检索+生成
```

## 技术栈说明

### 使用的库（基础工具，非RAG框架）

1. **sentence-transformers**：仅用于生成嵌入向量，不用于检索逻辑
2. **FAISS**：仅用于向量存储和快速搜索，相似度计算自定义
3. **python-docx**：仅用于解析Word文档
4. **openai**：仅用于调用API，prompt构建自定义
5. **FastAPI**：仅用于构建API服务

### 不使用的框架

- ❌ LangChain
- ❌ Haystack
- ❌ LlamaIndex
- ❌ 任何现成的RAG框架

## 核心优势

1. **完全可控**：每个步骤都可以自定义和优化
2. **易于理解**：代码清晰展示RAG的每个环节
3. **灵活扩展**：可以轻松修改分块策略、检索算法、prompt模板
4. **学习价值**：深入理解RAG的工作原理

## 扩展建议

如果需要扩展功能，可以修改以下部分：

1. **分块策略**：修改`chunk_text`方法，实现语义分块、滑动窗口等
2. **检索算法**：修改`retrieve`方法，实现重排序、混合检索等
3. **Prompt工程**：修改`generate_answer`方法，优化prompt模板
4. **多模型支持**：扩展`generate_answer`方法，支持其他大模型API

## 总结

本项目展示了如何**从零构建**一个RAG系统，核心检索和生成流程完全自实现，不依赖任何现成的RAG框架。这有助于深入理解RAG的工作原理，并为后续的定制化开发打下基础。

