# RAG知识库系统

一个从零构建的简单RAG（Retrieval-Augmented Generation）知识库系统，支持Word文档上传、向量检索和基于大模型的智能问答。

## 核心特性

- ✅ **自定义RAG实现**：核心检索和生成流程完全自实现，不依赖LangChain等框架
- ✅ **Word文档支持**：支持上传和解析.docx格式文档
- ✅ **向量检索**：使用FAISS进行高效的向量相似度检索
- ✅ **大模型集成**：支持OpenAI GPT系列API进行生成
- ✅ **Web界面**：简洁的单页应用，支持文件上传和交互查询

## 系统架构

```
用户上传Word文档
    ↓
文档解析和文本提取
    ↓
文本分块（chunking）
    ↓
向量嵌入（embedding）
    ↓
向量存储（FAISS索引）
    ↓
用户查询 → 查询向量化 → 相似度检索 → 检索相关文档块
    ↓
整合检索结果 + 用户查询 → 大模型API → 生成回答
```

## 安装步骤

### 1. 环境要求

- Python 3.10+
- pip包管理器

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置API密钥

创建 `.env` 文件（可选，或直接在代码中配置）：

```env
OPENAI_API_KEY=your_openai_api_key_here
```

或者在 `backend/rag_core.py` 中直接设置API密钥。

## 运行步骤

### 启动后端服务

**方法1：使用启动脚本（推荐）**

```bash
python run_backend.py
```

**方法2：直接运行**

```bash
cd backend
python main.py
```

**方法3：使用uvicorn命令**

```bash
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

后端服务将在 `http://localhost:8000` 启动。

### 访问前端

**方法1：直接打开文件（可能遇到CORS问题）**

直接双击 `frontend/index.html` 文件在浏览器中打开。

**方法2：使用Python HTTP服务器（推荐）**

```bash
cd frontend
python -m http.server 8080
```

然后访问 `http://localhost:8080`

**方法3：使用Node.js http-server**

```bash
cd frontend
npx http-server -p 8080
```

然后访问 `http://localhost:8080`

## 使用说明

1. **上传文档**：点击"选择文件"按钮，选择.docx格式的Word文档
2. **索引文档**：点击"上传并索引"按钮，系统将解析文档并构建向量索引
3. **查询知识库**：在查询框中输入问题，点击"查询"按钮
4. **查看结果**：系统将显示检索到的相关文档片段和AI生成的回答

## 项目结构

```
RAGPro/
├── backend/
│   ├── main.py              # FastAPI应用入口
│   ├── rag_core.py          # 核心RAG逻辑（自定义实现）
│   └── models.py            # 数据模型
├── frontend/
│   ├── index.html           # 前端单页应用
│   └── style.css            # 样式文件
├── uploads/                 # 上传文档存储目录
├── vector_store/            # 向量索引存储目录
├── requirements.txt         # Python依赖
└── README.md               # 项目说明
```

## 技术栈

- **后端**：FastAPI（轻量级API框架）
- **前端**：HTML + JavaScript（原生，无框架依赖）
- **文档解析**：python-docx
- **向量嵌入**：sentence-transformers（all-MiniLM-L6-v2模型）
- **向量存储**：FAISS（Facebook AI Similarity Search）
- **大模型**：OpenAI GPT-3.5-turbo API

## 核心实现说明

本系统完全自定义实现了RAG的核心流程：

1. **文档处理**：手动解析Word文档，提取纯文本
2. **文本分块**：自定义分块逻辑，按固定大小和重叠窗口切分
3. **向量嵌入**：使用sentence-transformers生成向量，但检索逻辑自实现
4. **向量检索**：手动计算余弦相似度，使用FAISS加速但检索逻辑自定义
5. **提示构建**：自定义prompt模板，整合检索结果和用户查询
6. **生成调用**：直接调用OpenAI API，但整个RAG流程是自实现的

## 注意事项

- 首次运行需要下载嵌入模型，可能需要一些时间
- 确保有有效的OpenAI API密钥
- 上传的文档建议为纯文本内容，复杂格式可能影响解析效果
- 向量索引存储在本地，重启服务后需要重新上传文档

## 许可证

MIT License

