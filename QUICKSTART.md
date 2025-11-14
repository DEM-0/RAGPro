# 快速开始指南

## 5分钟快速上手

### 第一步：安装依赖

```bash
pip install -r requirements.txt
```

**注意**：首次安装可能需要几分钟，因为需要下载嵌入模型。

### 第二步：配置API密钥

设置OpenAI API密钥（二选一）：

**方法1：环境变量**
```bash
# Windows PowerShell
$env:OPENAI_API_KEY="your_api_key_here"

# Windows CMD
set OPENAI_API_KEY=your_api_key_here

# Linux/Mac
export OPENAI_API_KEY="your_api_key_here"
```

**方法2：创建.env文件**
```bash
# 复制示例文件
copy .env .env  # Windows
# 或
cp .env .env    # Linux/Mac

# 编辑.env文件，填入你的API密钥
```

### 第三步：启动后端

```bash
python run_backend.py
```

看到以下输出表示启动成功：
```
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### 第四步：启动前端

打开新的终端窗口：

```bash
cd frontend
python -m http.server 8080
```

### 第五步：使用系统

1. 在浏览器中打开 `http://localhost:8080`
2. 上传一个.docx格式的Word文档
3. 等待索引完成（会显示文档块数量）
4. 在查询框中输入问题
5. 查看AI回答和相关文档片段

## 常见问题

### Q: 上传文档后显示"文档内容为空"？

**A**: 请确保：
- 文档是.docx格式（不是.doc）
- 文档中包含实际文本内容（不是只有图片）
- 文档没有被加密或保护

### Q: 查询时提示"未配置OpenAI API密钥"？

**A**: 请检查：
- 环境变量是否正确设置
- API密钥是否有效
- 后端服务是否重启以加载新的环境变量

### Q: 前端无法连接到后端？

**A**: 请检查：
- 后端服务是否正在运行（http://localhost:8000）
- 浏览器控制台是否有CORS错误
- 防火墙是否阻止了连接

### Q: 向量索引构建很慢？

**A**: 这是正常的，因为：
- 首次运行需要下载嵌入模型（约100MB）
- 文档分块和向量化需要时间
- 大文档（>10MB）可能需要几分钟

## 测试建议

1. **小文档测试**：先用一个简单的1-2页Word文档测试
2. **检查索引**：上传后查看系统状态，确认文档块数量正确
3. **简单查询**：先问一些文档中明确包含的问题
4. **复杂查询**：测试需要综合多个文档片段的问题

## 性能优化建议

- **分块大小**：默认500字符，可根据文档类型调整
- **检索数量**：默认3个文档块，可根据需要增加
- **模型选择**：可以尝试其他嵌入模型（在rag_core.py中修改）

## 下一步

- 阅读完整的README.md了解系统架构
- 查看backend/rag_core.py了解核心实现
- 根据需要自定义分块策略和prompt模板

