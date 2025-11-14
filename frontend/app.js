/**
 * 前端应用逻辑
 */
const API_BASE_URL = 'http://localhost:8000';

// DOM元素
const fileInput = document.getElementById('fileInput');
const selectFileBtn = document.getElementById('selectFileBtn');
const fileName = document.getElementById('fileName');
const uploadBtn = document.getElementById('uploadBtn');
const uploadStatus = document.getElementById('uploadStatus');
const queryInput = document.getElementById('queryInput');
const queryBtn = document.getElementById('queryBtn');
const queryStatus = document.getElementById('queryStatus');
const resultsSection = document.getElementById('resultsSection');
const answerContent = document.getElementById('answerContent');
const chunksContent = document.getElementById('chunksContent');
const systemStatus = document.getElementById('systemStatus');
const topKInput = document.getElementById('topK');

// 初始化
document.addEventListener('DOMContentLoaded', () => {
    checkSystemStatus();
    setInterval(checkSystemStatus, 30000); // 每30秒检查一次状态
});

// 选择文件
selectFileBtn.addEventListener('click', () => {
    fileInput.click();
});

fileInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) {
        fileName.textContent = `已选择: ${file.name}`;
        uploadBtn.disabled = false;
    }
});

// 上传文档
uploadBtn.addEventListener('click', async () => {
    const file = fileInput.files[0];
    if (!file) {
        showStatus(uploadStatus, '请先选择文件', 'error');
        return;
    }

    uploadBtn.disabled = true;
    uploadBtn.textContent = '上传中...';
    showStatus(uploadStatus, '正在上传并处理文档，请稍候...', 'info');

    try {
        const formData = new FormData();
        formData.append('file', file);

        const response = await fetch(`${API_BASE_URL}/upload`, {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || '上传失败');
        }

        const result = await response.json();
        showStatus(uploadStatus, 
            `✅ 上传成功！已索引 ${result.chunks_count} 个文档块`, 
            'success'
        );
        
        // 清空文件选择
        fileInput.value = '';
        fileName.textContent = '';
        uploadBtn.disabled = true;
        
        // 启用查询按钮
        queryBtn.disabled = false;
        
        // 更新系统状态
        checkSystemStatus();
    } catch (error) {
        showStatus(uploadStatus, `❌ 错误: ${error.message}`, 'error');
    } finally {
        uploadBtn.disabled = false;
        uploadBtn.textContent = '上传并索引';
    }
});

// 查询知识库
queryBtn.addEventListener('click', async () => {
    const query = queryInput.value.trim();
    if (!query) {
        showStatus(queryStatus, '请输入查询问题', 'error');
        return;
    }

    queryBtn.disabled = true;
    queryBtn.textContent = '查询中...';
    showStatus(queryStatus, '正在查询，请稍候...', 'info');
    resultsSection.style.display = 'none';

    try {
        const topK = parseInt(topKInput.value) || 3;
        const response = await fetch(`${API_BASE_URL}/query`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                query: query,
                top_k: topK
            })
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || '查询失败');
        }

        const result = await response.json();
        
        // 显示结果
        displayResults(result);
        showStatus(queryStatus, '✅ 查询完成', 'success');
    } catch (error) {
        showStatus(queryStatus, `❌ 错误: ${error.message}`, 'error');
    } finally {
        queryBtn.disabled = false;
        queryBtn.textContent = '查询';
    }
});

// 回车键查询
queryInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter' && e.ctrlKey) {
        queryBtn.click();
    }
});

// 显示查询结果
function displayResults(result) {
    // 显示AI回答
    answerContent.textContent = result.answer;
    
    // 显示检索到的文档片段
    chunksContent.innerHTML = '';
    if (result.retrieved_chunks && result.retrieved_chunks.length > 0) {
        result.retrieved_chunks.forEach((chunk, index) => {
            const chunkDiv = document.createElement('div');
            chunkDiv.className = 'chunk-item';
            chunkDiv.innerHTML = `
                <h4>文档片段 ${index + 1} (ID: ${chunk.chunk_id})</h4>
                <p>${escapeHtml(chunk.text)}</p>
            `;
            chunksContent.appendChild(chunkDiv);
        });
    } else {
        chunksContent.innerHTML = '<p style="color: #999;">未检索到相关文档片段</p>';
    }
    
    resultsSection.style.display = 'block';
    resultsSection.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

// 检查系统状态
async function checkSystemStatus() {
    try {
        const response = await fetch(`${API_BASE_URL}/status`);
        if (response.ok) {
            const status = await response.json();
            systemStatus.innerHTML = `
                <p><strong>文档块数量:</strong> ${status.chunks_count}</p>
                <p><strong>索引状态:</strong> ${status.index_built ? '✅ 已构建' : '❌ 未构建'}</p>
                <p><strong>嵌入模型:</strong> ${status.embedding_model}</p>
            `;
            
            // 如果有文档，启用查询按钮
            if (status.chunks_count > 0) {
                queryBtn.disabled = false;
            }
        }
    } catch (error) {
        systemStatus.innerHTML = `<p style="color: #dc3545;">无法连接到后端服务: ${error.message}</p>`;
    }
}

// 显示状态消息
function showStatus(element, message, type) {
    element.textContent = message;
    element.className = `status-message ${type}`;
    
    // 3秒后自动隐藏成功消息
    if (type === 'success') {
        setTimeout(() => {
            element.style.display = 'none';
        }, 5000);
    }
}

// HTML转义
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

