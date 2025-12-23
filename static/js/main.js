// 全局变量
let currentStockCode = '';
let currentStockData = null;

// 页面加载完成后初始化
$(document).ready(function() {
    try {
        initializeEventHandlers();
        console.log('事件处理器初始化完成');
    } catch (e) {
        console.error('初始化事件处理器时出错:', e);
    }
});

// 初始化事件处理器
function initializeEventHandlers() {
    console.log('初始化事件处理器');
    
    // 股票查询表单提交
    $('#searchForm').on('submit', function(e) {
        console.log('搜索表单提交事件触发');
        e.preventDefault();
        const stockCode = $('#stockCode').val().trim().toUpperCase();
        
        if (!stockCode) {
            console.log('请输入股票代码');
            showError('请输入股票代码');
            return false;
        }
        
        console.log('开始查询股票:', stockCode);
        searchStock(stockCode);
    });
    
    // 刷新数据按钮
    $('#refreshData').on('click', function() {
        if (currentStockCode) {
            searchStock(currentStockCode);
        }
    });
    
    // 运行预测按钮
    $('#runPredictions').on('click', function() {
        if (currentStockCode) {
            runPredictions(currentStockCode);
        }
    });
    
    // 发送AI对话消息
    $('#sendChat').on('click', sendChatMessage);
    $('#chatInput').on('keypress', function(e) {
        if (e.which === 13) { // Enter键
            sendChatMessage();
        }
    });
}

// 搜索股票
function searchStock(stockCode) {
    console.log('执行搜索股票:', stockCode);
    showLoading();
    hideError();
    
    $.ajax({
        url: `/api/stock/search`,
        method: 'POST',
        contentType: 'application/json',
        data: JSON.stringify({ stock_code: stockCode }),
        success: function(response) {
            console.log('搜索成功:', response);
            if (response.success) {
                currentStockCode = stockCode;
                loadStockDetail(stockCode);
            } else {
                showError(response.message || '查询失败');
            }
        },
        error: function(xhr, status, error) {
            console.error('搜索失败:', error);
            let errorMessage = '查询失败';
            if (xhr.responseJSON && xhr.responseJSON.message) {
                errorMessage = xhr.responseJSON.message;
            }
            showError(errorMessage);
        },
        complete: function() {
            hideLoading();
        }
    });
}

// 加载股票详情
function loadStockDetail(stockCode) {
    console.log('加载股票详情:', stockCode);
    // 加载股票基本信息
    $.ajax({
        url: `/api/stock/${stockCode}`,
        method: 'GET',
        success: function(response) {
            if (response.success) {
                const stock = response.data;
                $('#stockName').text(`${stock.name} (${stock.stock_code})`);
                $('#displayStockCode').text(stock.stock_code);
                $('#industry').text(stock.industry || 'N/A');
                $('#market').text(stock.market || 'N/A');
                
                // 获取最新价格
                getLatestPrice(stockCode);
                
                // 加载其他数据
                loadChartData(stockCode);
                loadNews(stockCode);
                loadPredictions(stockCode);
                loadAIAnalysis(stockCode);
                
                // 显示股票详情区域
                $('#stockDetail').show();
                
                // 滚动到股票详情
                $('html, body').animate({
                    scrollTop: $('#stockDetail').offset().top - 20
                }, 500);
            } else {
                showError(response.message || '获取股票信息失败');
            }
        },
        error: function(xhr, status, error) {
            showError('获取股票信息失败: ' + error);
        }
    });
}

// 获取最新价格
function getLatestPrice(stockCode) {
    $.ajax({
        url: `/api/stock/${stockCode}/data`,
        method: 'GET',
        success: function(response) {
            if (response.success && response.data.length > 0) {
                const latestData = response.data[0]; // 最新数据在第一个
                $('#latestPrice').text(latestData.close.toFixed(2));
            }
        },
        error: function(xhr, status, error) {
            console.error('获取最新价格失败:', error);
        }
    });
}

// 加载图表数据
function loadChartData(stockCode) {
    $.ajax({
        url: `/api/stock/${stockCode}/chart`,
        method: 'GET',
        success: function(response) {
            if (response.success) {
                currentStockData = response.data;
                renderCandlestickChart(response.data);
            } else {
                showError('获取图表数据失败: ' + response.message);
            }
        },
        error: function(xhr, status, error) {
            showError('获取图表数据失败: ' + error);
        }
    });
}

// 渲染K线图
function renderCandlestickChart(data) {
    if (!data.dates || data.dates.length === 0) {
        $('#candlestickChart').html('<p class="text-center text-muted">暂无图表数据</p>');
        return;
    }
    
    const trace = {
        x: data.dates,
        open: data.opens,
        high: data.highs,
        low: data.lows,
        close: data.closes,
        type: 'candlestick',
        name: 'K线'
    };
    
    const layout = {
        title: '股票K线图',
        xaxis: {
            title: '日期',
            rangeslider: {visible: false}
        },
        yaxis: {
            title: '价格'
        },
        height: 500
    };
    
    Plotly.newPlot('candlestickChart', [trace], layout);
}

// 加载新闻
function loadNews(stockCode) {
    $.ajax({
        url: `/api/stock/${stockCode}/news`,
        method: 'GET',
        success: function(response) {
            if (response.success) {
                renderNewsList(response.data);
            } else {
                showError('获取新闻数据失败: ' + response.message);
            }
        },
        error: function(xhr, status, error) {
            showError('获取新闻数据失败: ' + error);
        }
    });
}

// 渲染新闻列表
function renderNewsList(newsList) {
    const newsContainer = $('#newsList');
    newsContainer.empty();
    
    if (newsList.length === 0) {
        newsContainer.append('<div class="list-group-item text-center text-muted">暂无相关新闻</div>');
        return;
    }
    
    newsList.forEach(function(news) {
        const newsItem = $(`
            <a href="${news.url || '#'}" target="_blank" class="list-group-item list-group-item-action">
                <div class="d-flex w-100 justify-content-between">
                    <h5 class="mb-1">${news.title}</h5>
                    <small>${formatDate(news.publish_date)}</small>
                </div>
                <p class="mb-1">${news.content || '无内容摘要'}</p>
                <small class="text-muted">${news.url || ''}</small>
            </a>
        `);
        newsContainer.append(newsItem);
    });
}

// 加载预测结果
function loadPredictions(stockCode) {
    $.ajax({
        url: `/api/stock/${stockCode}/predictions`,
        method: 'GET',
        success: function(response) {
            if (response.success) {
                renderPredictions(response.data);
            } else {
                showError('获取预测数据失败: ' + response.message);
            }
        },
        error: function(xhr, status, error) {
            showError('获取预测数据失败: ' + error);
        }
    });
}

// 渲染预测结果
function renderPredictions(predictions) {
    const container = $('#predictionResults');
    container.empty();
    
    if (predictions.length === 0) {
        container.append('<p class="text-center text-muted">暂无预测结果，点击"运行机器学习预测"按钮生成预测</p>');
        return;
    }
    
    // 按类型组织预测结果
    const predictionByType = {
        'classification': null,
        'regression': null,
        'clustering': null
    };
    
    // 遢找每个类型的最新预测
    predictions.forEach(prediction => {
        const type = prediction.prediction_type;
        if ((predictionByType[type] === null || 
             new Date(prediction.created_at) > new Date(predictionByType[type].created_at)) &&
             ['classification', 'regression', 'clustering'].includes(type)) {
            predictionByType[type] = prediction;
        }
    });
    
    // 为每个类型创建卡片
    Object.entries(predictionByType).forEach(([type, prediction]) => {
        if (prediction !== null) {
            // 解析预测结果
            let result;
            try {
                // 尝试解析prediction_result字段，它可能是一个JSON字符串
                result = typeof prediction.prediction_result === 'string' 
                    ? JSON.parse(prediction.prediction_result) 
                    : prediction.prediction_result;
            } catch (e) {
                // 如果解析失败，将整个结果对象作为raw_result处理
                result = {
                    raw_result: prediction.prediction_result,
                    type: prediction.prediction_type,
                    confidence: prediction.confidence
                };
            }
            
            // 根据预测类型创建不同的显示格式
            let contentHtml = '';
            
            if (type === 'classification') {
                // 分类预测结果格式化
                contentHtml += `<p><strong>预测类型:</strong> 分类预测（涨跌趋势）</p>`;
                if (result.prediction) {
                    const trendClass = result.prediction === '上涨' ? 'success' : result.prediction === '下跌' ? 'danger' : 'warning';
                    contentHtml += `<p><strong>预测趋势:</strong> <span class="badge bg-${trendClass}">${result.prediction}</span></p>`;
                }
                if (result.confidence) {
                    contentHtml += `<p><strong>总体置信度:</strong> ${(result.confidence * 100).toFixed(2)}%</p>`;
                }
                if (result.detailed_confidence) {
                    contentHtml += `<p><strong>各类别置信度:</strong></p><ul class="list-unstyled ms-3">`;
                    for (const [trend, conf] of Object.entries(result.detailed_confidence)) {
                        const trendClass = trend === '上涨' ? 'text-success' : trend === '下跌' ? 'text-danger' : 'text-warning';
                        contentHtml += `<li><span class="${trendClass}">${trend}:</span> ${(conf * 100).toFixed(2)}%</li>`;
                    }
                    contentHtml += `</ul>`;
                }
                if (result.model_accuracy) {
                    contentHtml += `<p><strong>模型准确率:</strong> ${(result.model_accuracy * 100).toFixed(2)}%</p>`;
                }
                if (result.data_note) {
                    contentHtml += `<p class="text-muted"><small>数据说明: ${result.data_note}</small></p>`;
                }
                if (result.feature_importance) {
                    // 显示前5个最重要的特征
                    const topFeatures = Object.entries(result.feature_importance)
                        .sort((a, b) => b[1] - a[1])
                        .slice(0, 5);
                    if (topFeatures.length > 0) {
                        contentHtml += `<p><strong>关键影响因素 (Top 5):</strong></p><ul class="list-unstyled ms-3">`;
                        topFeatures.forEach(([feature, importance]) => {
                            contentHtml += `<li>${feature}: ${(importance * 100).toFixed(2)}%</li>`;
                        });
                        contentHtml += `</ul>`;
                    }
                }
            } else if (type === 'regression') {
                // 回归预测结果格式化
                contentHtml += `<p><strong>预测类型:</strong> 回归预测（价格预测）</p>`;
                if (result.current_price !== undefined) {
                    contentHtml += `<p><strong>当前价格:</strong> ¥${result.current_price.toFixed(2)}</p>`;
                }
                if (result.predicted_price !== undefined) {
                    contentHtml += `<p><strong>预测价格:</strong> ¥${result.predicted_price.toFixed(2)}</p>`;
                }
                if (result.price_range) {
                    contentHtml += `<p><strong>价格区间:</strong> ¥${result.price_range.lower.toFixed(2)} - ¥${result.price_range.upper.toFixed(2)}</p>`;
                }
                if (result.price_change_pct) {
                    const changeClass = result.price_change_pct >= 0 ? 'text-success' : 'text-danger';
                    const changeSign = result.price_change_pct >= 0 ? '+' : '';
                    contentHtml += `<p><strong>预测变化:</strong> <span class="${changeClass}">${changeSign}${result.price_change_pct.toFixed(2)}%</span></p>`;
                }
                if (result.confidence) {
                    contentHtml += `<p><strong>预测置信度:</strong> ${(result.confidence * 100).toFixed(2)}%</p>`;
                }
                if (result.feature_importance) {
                    // 显示前5个最重要的特征
                    const topFeatures = Object.entries(result.feature_importance)
                        .sort((a, b) => b[1] - a[1])
                        .slice(0, 5);
                    if (topFeatures.length > 0) {
                        contentHtml += `<p><strong>关键影响因素 (Top 5):</strong></p><ul class="list-unstyled ms-3">`;
                        topFeatures.forEach(([feature, importance]) => {
                            contentHtml += `<li>${feature}: ${(importance * 100).toFixed(2)}%</li>`;
                        });
                        contentHtml += `</ul>`;
                    }
                }
            } else if (type === 'clustering') {
                // 聚类预测结果格式化
                contentHtml += `<p><strong>预测类型:</strong> 聚类分析（模式识别）</p>`;
                if (result.current_cluster !== undefined) {
                    contentHtml += `<p><strong>当前聚类:</strong> ${result.current_cluster}</p>`;
                }
                if (result.cluster_count !== undefined) {
                    contentHtml += `<p><strong>聚类总数:</strong> ${result.cluster_count}</p>`;
                }
                if (result.pattern_analysis) {
                    contentHtml += `<p><strong>模式分析:</strong> ${result.pattern_analysis}</p>`;
                }
                if (result.cluster_quality) {
                    contentHtml += `<p><strong>聚类质量评估:</strong></p><ul class="list-unstyled ms-3">`;
                    if (result.cluster_quality.silhouette_score) {
                        contentHtml += `<li>轮廓系数: ${result.cluster_quality.silhouette_score.toFixed(3)}</li>`;
                    }
                    if (result.cluster_quality.calinski_harabasz_score) {
                        contentHtml += `<li>Calinski-Harabasz指数: ${result.cluster_quality.calinski_harabasz_score.toFixed(3)}</li>`;
                    }
                    contentHtml += `</ul>`;
                }
                if (result.similarity_score) {
                    contentHtml += `<p><strong>相似度评分:</strong> ${(result.similarity_score * 100).toFixed(2)}%</p>`;
                }
            } else {
                // 如果是原始结果格式或其他类型
                contentHtml += `<p><strong>预测类型:</strong> ${type}</p>`;
                if (result.raw_result) {
                    // 如果是原始结果，直接显示（这种情况应该很少见）
                    contentHtml += `<p><strong>预测结果:</strong> ${result.raw_result}</p>`;
                } else {
                    // 显示整个结果对象
                    contentHtml += `<p><strong>预测结果:</strong></p>`;
                    contentHtml += `<pre class="small">${JSON.stringify(result, null, 2)}</pre>`;
                }
            }
            
            // 添加到容器
            const cardClass = type === 'classification' ? 'border-primary' : 
                             type === 'regression' ? 'border-success' : 'border-info';
            const headerBg = type === 'classification' ? 'bg-primary' : 
                            type === 'regression' ? 'bg-success' : 'bg-info';
                            
            container.append(`
                <div class="card mb-3 ${cardClass}">
                    <div class="card-header ${headerBg} text-white">
                        <h5 class="mb-0">${type === 'classification' ? '📈 分类预测' : type === 'regression' ? '💰 回归预测' : '📊 聚类分析'}</h5>
                        <small>更新时间: ${formatDateTime(prediction.created_at)}</small>
                    </div>
                    <div class="card-body">
                        ${contentHtml}
                    </div>
                </div>
            `);
        }
    });
    
    // 如果没有找到任何有效类型的预测，显示原始的第一个
    if (!predictionByType.classification && !predictionByType.regression && !predictionByType.clustering) {
        const latestPrediction = predictions[0];
        // ... (原始处理逻辑)
    }
    
    // 如果没有任何预测结果被展示，添加提示信息
    if (container.children().length === 0) {
        container.append('<p class="text-center text-muted">暂无有效的分类、回归或聚类预测结果</p>');
    }
}

// 加载AI分析
function loadAIAnalysis(stockCode) {
    $.ajax({
        url: `/api/stock/${stockCode}/ai_analysis`,
        method: 'GET',
        success: function(response) {
            if (response.success) {
                renderAIAnalysis(response.data);
            } else {
                showError('获取AI分析数据失败: ' + response.message);
            }
        },
        error: function(xhr, status, error) {
            showError('获取AI分析数据失败: ' + error);
        }
    });
}

// 运行预测
function runPredictions(stockCode) {
    // 显示进度模态框
    const modal = new bootstrap.Modal(document.getElementById('predictionModal'));
    modal.show();
    
    $('#predictionProgress').css('width', '0%');
    $('#predictionProgressText').text('正在运行分类预测...');
    
    $.ajax({
        url: `/api/stock/${stockCode}/predict`,
        method: 'GET',
        success: function(response) {
            if (response.success) {
                $('#predictionProgress').css('width', '100%');
                $('#predictionProgressText').text('预测完成！');
                
                // 延迟关闭模态框并刷新数据
                setTimeout(function() {
                    modal.hide();
                    loadPredictions(stockCode);
                    loadAIAnalysis(stockCode);
                    showPredictionSuccess();
                }, 1000);
            } else {
                modal.hide();
                showError('运行预测失败: ' + response.message);
            }
        },
        error: function(xhr, status, error) {
            modal.hide();
            showError('运行预测失败: ' + error);
        }
    });
}

// 显示预测成功消息
function showPredictionSuccess() {
    $('#predictionStatus').html('<div class="alert alert-success">预测已更新完成！</div>');
    setTimeout(function() {
        $('#predictionStatus').empty();
    }, 3000);
}

// 发送AI对话消息
function sendChatMessage() {
    const message = $('#chatInput').val().trim();
    if (!message) return;
    
    // 添加用户消息到聊天记录
    addMessageToChat('user', message);
    $('#chatInput').val('');
    
    // 发送消息到后端
    $.ajax({
        url: '/api/chat',
        method: 'POST',
        contentType: 'application/json',
        data: JSON.stringify({ 
            message: message,
            stock_code: currentStockCode 
        }),
        success: function(response) {
            if (response.success) {
                addMessageToChat('assistant', response.response);
            } else {
                addMessageToChat('assistant', '抱歉，AI暂时无法回应您的问题。');
            }
        },
        error: function(xhr, status, error) {
            addMessageToChat('assistant', '网络错误，请稍后重试。');
        }
    });
}

// 添加消息到聊天记录
function addMessageToChat(sender, message) {
    const messageClass = sender === 'user' ? 'bg-primary text-white' : 'bg-light';
    const messageElement = $(`
        <div class="card mb-2 ${sender === 'user' ? 'ms-auto' : 'me-auto'}" style="max-width: 80%;">
            <div class="card-body ${messageClass}" style="border-radius: 10px;">
                <div class="card-text">${nl2br(message)}</div>
            </div>
        </div>
    `);
    
    $('#chatMessages').append(messageElement);
    
    // 滚动到最新消息
    $('#chatMessages').scrollTop($('#chatMessages')[0].scrollHeight);
}

// 显示加载指示器
function showLoading() {
    console.log('显示加载指示器');
    $('#loadingIndicator').show();
}

// 隐藏加载指示器
function hideLoading() {
    $('#loadingIndicator').hide();
}

// 显示错误信息
function showError(message) {
    console.log('显示错误:', message);
    $('#errorMessage').text(message).show();
    
    // 3秒后自动隐藏错误信息
    setTimeout(function() {
        $('#errorMessage').fadeOut();
    }, 3000);
}

// 隐藏错误信息
function hideError() {
    $('#errorMessage').hide();
}

// 格式化日期
function formatDate(dateString) {
    if (!dateString) return '';
    const date = new Date(dateString);
    return date.toLocaleDateString('zh-CN');
}

// 格式化日期时间
function formatDateTime(dateString) {
    if (!dateString) return '';
    const date = new Date(dateString);
    return date.toLocaleString('zh-CN');
}

// 换行符转换为<br>
function nl2br(str) {
    return str.replace(/\n/g, '<br>');
}

// 渲染AI分析
function renderAIAnalysis(analysisList) {
    const container = $('#aiAnalysis');
    container.empty();
    
    if (analysisList.length === 0) {
        container.append('<p class="text-center text-muted">暂无AI分析结果</p>');
        return;
    }
    
    // 只显示最新的AI分析
    const latestAnalysis = analysisList[0];
    
    // 解析和格式化AI分析内容
    const formattedContent = formatAIAnalysisContent(latestAnalysis.analysis_content);
    
    container.append(`
        <div class="card">
            <div class="card-header d-flex justify-content-between align-items-center">
                <h5 class="mb-0">AI分析结果</h5>
                <span class="badge bg-primary">${latestAnalysis.analysis_type || '分析'}</span>
            </div>
            <div class="card-body">
                <small class="text-muted d-block mb-3">${formatDateTime(latestAnalysis.created_at)}</small>
                <div class="ai-analysis-content">
                    ${formattedContent}
                </div>
            </div>
        </div>
    `);
}

// 格式化AI分析内容，处理Markdown格式
function formatAIAnalysisContent(content) {
    if (!content) return '';
    
    // 转换换行符为HTML换行
    let html = content.replace(/\n/g, '<br>');
    
    // 处理标题 (# 标题)
    html = html.replace(/<br>#\s*(.*?)<br>/g, '<br><h5 class="mt-3 mb-2">$1</h5><br>');
    html = html.replace(/<br>##\s*(.*?)<br>/g, '<br><h6 class="mt-2 mb-2">$1</h6><br>');
    
    // 处理粗体 (**text** or __text__)
    html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    html = html.replace(/__(.*?)__/g, '<strong>$1</strong>');
    
    // 处理列表项 (- item or * item)
    html = html.replace(/<br>\s*[-*]\s+(.*?)(?=<br>\s*[-*]|<br><br>|$)/g, '<li>$1</li>');
    
    // 将连续的列表项包装到<ul>中
    html = html.replace(/(<li>.*?<\/li>)+/g, '<ul class="list-unstyled ms-3">$&</ul>');
    
    // 处理引用 (> text)
    html = html.replace(/<br>>\s+(.*?)(?=<br>|$)/g, '<br><blockquote class="blockquote small text-muted ms-3">$1</blockquote>');
    
    // 处理代码块
    html = html.replace(/`([^`]+)`/g, '<code class="bg-light px-1 rounded">$1</code>');
    
    // 清理多余的换行标签
    html = html.replace(/<br><br>/g, '<br>');
    html = html.replace(/<br><\/div>/g, '</div>');
    html = html.replace(/<br><\/li>/g, '</li>');
    
    return html;
}
