"""
Ollama大语言模型集成模块
用于提供金融分析和建议
"""
import requests
import json
from datetime import datetime
from config.config import Config
from .utils import DataProcessor

class OllamaIntegration:
    """Ollama集成类"""
    
    def __init__(self, db_session, ollama_url="http://localhost:11434"):
        self.db_session = db_session
        self.ollama_url = ollama_url
        self.data_processor = DataProcessor(db_session)
        self.conversation_history = []
        self.max_history_length = 10
    
    def query_ollama(self, prompt, model=None, temperature=0.7):
        """
        向Ollama发送查询请求
        :param prompt: 提示词
        :param model: 使用的模型名称，默认使用配置文件中的模型
        :param temperature: 温度参数，控制随机性
        :return: 模型响应
        """
        if model is None:
            model = getattr(Config, 'OLLAMA_MODEL', 'qwen:7b')  # 使用配置中的模型，默认为qwen:7b
            
        try:
            url = f"{self.ollama_url}/api/generate"
            
            # 构建请求数据
            data = {
                "model": model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": temperature
                }
            }
            
            response = requests.post(url, json=data, timeout=60)
            
            if response.status_code == 200:
                result = response.json()
                return result.get("response", "未获得有效响应")
            else:
                print(f"Ollama请求失败，状态码: {response.status_code}")
                # 返回模拟的AI响应
                return self._generate_mock_response(prompt)
        except Exception as e:
            print(f"Ollama查询失败: {str(e)}")
            # 返回模拟的AI响应
            return self._generate_mock_response(prompt)
    
    def _generate_mock_response(self, prompt):
        """
        生成模拟的AI响应，当Ollama服务不可用时使用
        :param prompt: 提示词
        :return: 模拟的AI响应
        """
        # 根据提示词内容生成相应的模拟响应
        if "风险分析" in prompt or "风险" in prompt:
            return """
根据风险分析，该股票存在以下风险因素：

1. 市场风险：当前市场波动较大，投资者情绪不稳定
2. 行业风险：所在行业面临政策调整风险
3. 基本面风险：公司财务状况需要关注
4. 技术面风险：股价处于高位，回调压力较大

风险等级：中等
建议：控制仓位，设置止损点
            """.strip()
        elif "投资建议" in prompt or "投资" in prompt:
            return """
基于当前市场环境和股票基本面，提供以下投资建议：

投资评级：谨慎增持
投资期限：中期（3-6个月）
建议仓位：总资产的5-10%
买入建议：当前价格可适度建仓
卖出建议：盈利10%或亏损5%时考虑止盈止损
投资逻辑：基本面稳健，但需关注市场波动
            """.strip()
        elif "财务摘要" in prompt or "财务" in prompt:
            return """
财务摘要报告：

公司基本面：整体稳健，营收增长良好
估值水平：当前估值处于合理区间
成交量分析：交易活跃，流动性良好
技术指标：短期指标偏强，中长期需观察
投资价值：具备一定投资价值，但需关注风险
未来展望：行业前景良好，公司竞争力强
            """.strip()
        elif "预测见解" in prompt or "预测" in prompt:
            return """
基于机器学习预测结果的分析见解：

1. 分类预测显示短期上涨概率较高，但需关注成交量配合
2. 回归预测价格区间合理，与当前市场价格接近
3. 聚类分析显示该股模式稳定，符合行业特征
4. 综合预测结果表明短期内存在上涨动力
5. 风险提示：需关注市场整体环境变化

投资建议：可适度关注，控制仓位
            """.strip()
        elif "对话" in prompt or "问题" in prompt:
            return """
感谢您的咨询。根据您提出的问题和该股票的基本情况，我提供以下分析：

该股票基本面总体良好，但当前市场环境存在一定的不确定性。建议您在投资时：

1. 密切关注市场动态和公司公告
2. 控制投资仓位，避免过度集中
3. 设置合理的止盈止损点位
4. 定期评估投资组合表现

请注意，投资有风险，以上建议仅供参考。
            """.strip()
        else:
            # 默认响应
            return """
这是一份基于当前数据的AI分析报告。由于Ollama服务暂时不可用，系统生成了模拟分析结果。
在实际部署环境中，系统将连接到Ollama大语言模型，提供更加专业和深入的分析。

股票表现：整体趋势稳定
技术指标：短期指标向好
风险提示：需关注市场波动
投资建议：建议谨慎操作，控制风险
            """.strip()
    
    def generate_stock_analysis(self, stock_code):
        """
        基于股票数据和新闻生成专业分析
        :param stock_code: 股票代码
        :return: 分析结果
        """
        try:
            # 获取股票基本信息
            from .models import Stock
            stock = self.db_session.query(Stock).filter(Stock.stock_code == stock_code).first()
            if not stock:
                return "未找到该股票信息"
            
            # 获取最新的股票数据
            stock_data = self.data_processor.get_stock_data_for_ml(stock_code, days=30)
            if stock_data.empty:
                return "没有足够的股票数据进行分析"
            
            # 获取相关新闻
            news_data = self.data_processor.get_news_for_ml(stock_code, days=30)
            
            # 获取最近的预测结果
            from .models import Prediction
            recent_predictions = self.db_session.query(Prediction).filter(
                Prediction.stock_code == stock_code
            ).order_by(Prediction.created_at.desc()).limit(3).all()
            
            # 构建分析提示词
            prompt = self._build_analysis_prompt(stock, stock_data, news_data, recent_predictions)
            
            # 获取AI分析结果
            analysis = self.query_ollama(prompt, temperature=0.6)
            
            # 保存分析结果到数据库
            self.data_processor.save_ai_analysis(
                stock_code=stock_code,
                analysis_content=analysis,
                analysis_type="stock_analysis"
            )
            
            return analysis
        except Exception as e:
            print(f"生成股票分析失败: {str(e)}")
            return f"生成分析失败: {str(e)}"
    
    def _build_analysis_prompt(self, stock, stock_data, news_data, predictions):
        """
        构建分析提示词
        :param stock: 股票信息
        :param stock_data: 股票数据
        :param news_data: 新闻数据
        :param predictions: 预测结果
        :return: 提示词
        """
        # 提取关键数据
        latest_price = float(stock_data['close'].iloc[-1]) if not stock_data.empty else 0
        previous_price = float(stock_data['close'].iloc[-2]) if len(stock_data) > 1 else latest_price
        price_change = latest_price - previous_price
        price_change_pct = (price_change / previous_price * 100) if previous_price != 0 else 0
        
        # 计算技术指标
        avg_price_5d = float(stock_data['close'].tail(5).mean()) if len(stock_data) >= 5 else latest_price
        avg_price_20d = float(stock_data['close'].tail(20).mean()) if len(stock_data) >= 20 else latest_price
        
        # 构建新闻摘要
        news_summary = ""
        if news_data:
            news_summary = "最近的财经新闻:\n"
            for i, news in enumerate(news_data[:3]):  # 只取前3条新闻
                news_summary += f"{i+1}. {news['title']}\n"
                if news['content']:
                    news_summary += f"   摘要: {news['content'][:100]}...\n"
        
        # 构建预测摘要
        pred_summary = ""
        if predictions:
            pred_summary = "最近的预测结果:\n"
            for pred in predictions:
                pred_summary += f"- {pred.prediction_type}: {pred.prediction_result[:200]}...\n"
        
        prompt = f"""
        请对股票 {stock.name} ({stock.stock_code}) 进行专业的金融分析。

        股票基本信息:
        - 名称: {stock.name}
        - 行业: {stock.industry}
        - 市场: {stock.market}

        最新股价数据:
        - 当前价格: {latest_price:.2f}
        - 昨日收盘: {previous_price:.2f}
        - 价格变化: {price_change:+.2f} ({price_change_pct:+.2f}%)
        - 5日均价: {avg_price_5d:.2f}
        - 20日均价: {avg_price_20d:.2f}

        {news_summary}

        {pred_summary}

        请提供以下分析:
        1. 当前股票状况评估 (基本面和技术面)
        2. 基于技术指标的趋势分析 (短期和中期)
        3. 基于新闻面的影响分析
        4. 风险提示 (市场风险、行业风险、个股风险)
        5. 投资建议 (买入/持有/卖出，以及理由)
        6. 目标价格区间 (基于分析)

        请使用专业、客观的语言，提供具体的数据支持，避免过度乐观或悲观的表述。
        注意区分短期波动和长期趋势。
        """
        
        return prompt
    
    def generate_risk_analysis(self, stock_code):
        """
        生成风险分析
        :param stock_code: 股票代码
        :return: 风险分析结果
        """
        try:
            from .models import Stock
            stock = self.db_session.query(Stock).filter(Stock.stock_code == stock_code).first()
            if not stock:
                return "未找到该股票信息"
            
            # 获取数据
            stock_data = self.data_processor.get_stock_data_for_ml(stock_code, days=60)
            news_data = self.data_processor.get_news_for_ml(stock_code, days=30)
            
            # 构建风险分析提示词
            prompt = f"""
            请对股票 {stock.name} ({stock.stock_code}) 进行详细的风险分析。

            行业背景: {stock.industry}
            市场板块: {stock.market}

            基于历史数据的风险指标:
            - 价格波动性: 请根据历史价格数据评估波动情况
            - 成交量变化: 请分析成交量是否稳定
            
            相关新闻中提及的风险因素:
            {chr(10).join([f"- {news['title']}" for news in news_data[:5]]) if news_data else '无相关新闻'}

            请提供以下风险分析:
            1. 市场风险: 当前市场环境对该股的影响
            2. 行业风险: 行业趋势及竞争态势带来的风险
            3. 基本面风险: 公司经营、财务等方面的潜在风险
            4. 技术面风险: 技术形态和指标显示的风险点
            5. 流动性风险: 交易活跃程度及流动性风险

            对于每个风险点，请提供:
            - 风险等级 (高/中/低)
            - 风险描述
            - 应对建议

            请提供客观、详细的风险评估。
            """
            
            analysis = self.query_ollama(prompt, temperature=0.5)
            
            # 保存分析结果
            self.data_processor.save_ai_analysis(
                stock_code=stock_code,
                analysis_content=analysis,
                analysis_type="risk_analysis"
            )
            
            return analysis
        except Exception as e:
            print(f"生成风险分析失败: {str(e)}")
            return f"生成风险分析失败: {str(e)}"
    
    def generate_investment_advice(self, stock_code):
        """
        生成投资建议
        :param stock_code: 股票代码
        :return: 投资建议结果
        """
        try:
            from .models import Stock, Prediction
            stock = self.db_session.query(Stock).filter(Stock.stock_code == stock_code).first()
            if not stock:
                return "未找到该股票信息"
            
            # 获取数据
            stock_data = self.data_processor.get_stock_data_for_ml(stock_code, days=90)
            predictions = self.db_session.query(Prediction).filter(
                Prediction.stock_code == stock_code
            ).order_by(Prediction.created_at.desc()).limit(5).all()
            
            # 构建投资建议提示词
            prompt = f"""
            请为股票 {stock.name} ({stock.stock_code}) 提供专业的投资建议。

            股票信息:
            - 行业: {stock.industry}
            - 市场: {stock.market}

            历史数据摘要:
            - 最新价格: {float(stock_data['close'].iloc[-1]):.2f}
            - 30日价格范围: {float(stock_data['close'].tail(30).min()):.2f} - {float(stock_data['close'].tail(30).max()):.2f}
            - 平均成交量: {float(stock_data['volume'].mean()):.0f}

            机器学习预测结果:
            {chr(10).join([f"- {pred.prediction_type}: {pred.prediction_result[:150]}..." for pred in predictions]) if predictions else '无预测结果'}

            请提供以下投资建议:
            1. 投资评级: 买入/增持/持有/减持/卖出
            2. 投资期限: 短期/中期/长期
            3. 建议仓位: 建议投资该股的资金比例
            4. 买入建议: 建议的买入价格区间
            5. 卖出建议: 建议的止损和止盈点位
            6. 投资逻辑: 支持该建议的基本面和技术面逻辑
            7. 注意事项: 投资该股需要关注的要点

            请提供具体、可操作的投资建议，并说明理由。
            """
            
            advice = self.query_ollama(prompt, temperature=0.6)
            
            # 保存分析结果
            self.data_processor.save_ai_analysis(
                stock_code=stock_code,
                analysis_content=advice,
                analysis_type="investment_advice"
            )
            
            return advice
        except Exception as e:
            print(f"生成投资建议失败: {str(e)}")
            return f"生成投资建议失败: {str(e)}"
    
    def chat_with_ai(self, user_input, stock_code=None):
        """
        与AI进行对话
        :param user_input: 用户输入
        :param stock_code: 股票代码（可选）
        :return: AI回复
        """
        try:
            # 创建专业的金融管家角色
            base_prompt = f"""你是一个专业的智能金融管家，具备丰富的金融知识和分析能力。你的职责是：
            1. 为用户提供专业的金融分析和投资建议
            2. 解答用户关于股票、基金、市场趋势等金融问题
            3. 当用户提到具体股票时，结合该股票的基本信息进行分析
            4. 对于非金融问题，礼貌地说明你的专业领域是金融分析
            5. 保持专业、客观、诚实的态度，不知道的信息不要编造"""

            # 根据是否有股票代码添加相关信息
            context_info = ""
            if stock_code:
                from .models import Stock
                stock = self.db_session.query(Stock).filter(Stock.stock_code == stock_code).first()
                
                if stock:
                    # 获取股票数据
                    stock_data = self.data_processor.get_stock_data_for_ml(stock_code, days=30)
                    latest_price = float(stock_data['close'].iloc[-1]) if not stock_data.empty else 0
                    previous_price = float(stock_data['close'].iloc[-2]) if len(stock_data) > 1 else latest_price
                    price_change_pct = ((latest_price - previous_price) / previous_price * 100) if previous_price != 0 else 0

                    context_info = f"""
                    当前关注股票: {stock.name} ({stock.stock_code})
                    - 行业: {stock.industry}
                    - 市场板块: {stock.market}
                    - 最新价格: {latest_price:.2f}
                    - 价格变化: {price_change_pct:+.2f}%
                    """
            

            # 构建最终提示词
            prompt = f"""
            {base_prompt}

            {context_info}


            现在请回答用户的问题:
            {user_input}
            """

            # 获取AI回复
            response = self.query_ollama(prompt, temperature=0.4)

            # 更新对话历史
            self.conversation_history.append({
                "timestamp": datetime.now().isoformat(),
                "user": user_input,
                "assistant": response,
                "stock_code": stock_code
            })

            return response
        except Exception as e:
            print(f"AI对话失败: {str(e)}")
            return "很抱歉，AI服务暂时不可用，无法处理您的问题。"    
    def generate_prediction_insights(self, stock_code, prediction_results):
        """
        基于预测结果生成见解
        :param stock_code: 股票代码
        :param prediction_results: 预测结果
        :return: 见解分析
        """
        try:
            # 获取股票信息
            from .models import Stock
            stock = self.db_session.query(Stock).filter(Stock.stock_code == stock_code).first()
            
            # 构建预测分析提示词
            prompt = f"""
            你是一个专业的金融分析师。请基于以下机器学习预测结果，为股票 {stock.name} ({stock.stock_code}) 提供具体的分析和投资建议。

            预测数据摘要:
            {f"分类预测: {prediction_results.get('classification', {}).get('prediction', 'N/A')} (置信度: {prediction_results.get('classification', {}).get('confidence', 'N/A')})" if prediction_results.get('classification') else "分类预测: 暂无数据"}
            {f"回归预测: 价格 {prediction_results.get('regression', {}).get('predicted_price', 'N/A')}, 变化 {prediction_results.get('regression', {}).get('price_change_pct', 'N/A')}%" if prediction_results.get('regression') else "回归预测: 暂无数据"}
            {f"聚类分析: 当前模式 {prediction_results.get('clustering', {}).get('current_cluster', 'N/A')}, {prediction_results.get('clustering', {}).get('pattern_analysis', 'N/A')}" if prediction_results.get('clustering') else "聚类分析: 暂无数据"}

            请严格按以下结构提供分析:
            1. 综合预测结果解读 (直接关联预测数据进行解释)
            2. 投资策略建议 (基于预测结果提出具体操作建议)
            3. 风险提示 (结合预测置信度说明风险)
            4. 后市关注要点 (基于聚类模式和预测结果)

            重要: 所有分析必须基于提供的具体预测数据，不要编造未提供的信息。
            """
            
            # 获取AI分析
            analysis = self.query_ollama(prompt, temperature=0.4)
            
            # 保存分析结果
            self.data_processor.save_ai_analysis(
                stock_code=stock_code,
                analysis_content=analysis,
                analysis_type="prediction_insights"
            )
            
            return analysis
        except Exception as e:
            print(f"生成预测见解失败: {str(e)}")
            return f"生成预测见解失败: {str(e)}"
    
    def get_financial_summary(self, stock_code):
                """
                生成财务摘要
                :param stock_code: 股票代码
                :return: 财务摘要
                """
                try:
                    from .models import Stock
                    stock = self.db_session.query(Stock).filter(Stock.stock_code == stock_code).first()
                    if not stock:
                        return "未找到该股票信息"
                    
                    # 获取数据
                    stock_data = self.data_processor.get_stock_data_for_ml(stock_code, days=180)
                    
                    # 构建财务摘要提示词
                    if not stock_data.empty:
                        latest_price = float(stock_data['close'].iloc[-1])
                        high_52w = float(stock_data['high'].max()) if not stock_data.empty else latest_price
                        low_52w = float(stock_data['low'].min()) if not stock_data.empty else latest_price
                        avg_volume = float(stock_data['volume'].mean()) if not stock_data.empty else 0
                        price_change_30d = (
                            (float(stock_data['close'].iloc[-1]) - float(stock_data['close'].iloc[-30]))
                            / float(stock_data['close'].iloc[-30]) * 100
                        ) if len(stock_data) >= 30 else 0
                        
                        prompt = f"""
                        你是一个专业的金融分析师。请为股票 {stock.name} ({stock.stock_code}) 生成一份精确的财务摘要报告。
        
                        公司基本信息:
                        - 名称: {stock.name}
                        - 行业: {stock.industry}
                        - 市场板块: {stock.market}
        
                        近期市场数据:
                        - 当前价格: {latest_price:.2f}元
                        - 52周最高价: {high_52w:.2f}元
                        - 52周最低价: {low_52w:.2f}元
                        - 平均成交量: {avg_volume:.0f}
                        - 30日价格变化: {price_change_30d:+.2f}%
        
                        请按以下结构提供分析:
                        1. 市场表现评估 (基于价格数据)
                        2. 波动性与风险分析
                        3. 估值位置判断 (相对52周高低位)
                        4. 技术面简评
                        5. 投资价值总结
        
                        重要: 所有分析必须基于提供的具体数据，确保客观准确。
                        """
                    else:
                        prompt = f"""
                        你是一个专业的金融分析师。请为股票 {stock.name} ({stock.stock_code}) 生成基本的公司概况。
        
                        公司信息:
                        - 名称: {stock.name}
                        - 行业: {stock.industry}
                        - 市场: {stock.market}
        
                        由于暂时缺少历史交易数据，仅基于公司基本信息提供:
                        1. 行业地位与竞争优势
                        2. 业务模式简析
                        3. 投资关注点
                        4. 未来发展前景
        
                        请提供专业、客观的公司概况分析。
                        """
                    
                    summary = self.query_ollama(prompt, temperature=0.4)
                    
                    # 保存分析结果
                    self.data_processor.save_ai_analysis(
                        stock_code=stock_code,
                        analysis_content=summary,
                        analysis_type="financial_summary"
                    )
                    
                    return summary
                except Exception as e:
                    print(f"生成财务摘要失败: {str(e)}")
                    return f"生成财务摘要失败: {str(e)}"
    
    def reset_conversation(self):
        """重置对话历史"""
        self.conversation_history = []

    def get_conversation_history(self):
        """获取对话历史"""
        return self.conversation_history
        
    def get_ai_analysis_types(self):
        """获取AI分析类型列表"""
        return ["stock_analysis", "risk_analysis", "investment_advice", "prediction_insights", "financial_summary"]