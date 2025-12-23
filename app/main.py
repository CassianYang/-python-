"""
Flask应用主文件
实现所有API端点
"""
from flask import Flask, request, jsonify, render_template
from .models import db, Stock, StockData, News, Prediction, AIAnalysis
from .scraper import StockScraper, NewsScraper, validate_stock_code
from .utils import DataProcessor
from .ml_models import StockPredictor
from .ai_integration import OllamaIntegration
from .visualizer import StockVisualizer
from config.config import Config
from datetime import datetime
import os


def create_app():
    """创建Flask应用"""
    import os
    app = Flask(__name__, 
                template_folder='../templates',
                static_folder='../static')
    
    # 配置数据库
    app.config['SQLALCHEMY_DATABASE_URI'] = Config.SQLALCHEMY_DATABASE_URI
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = Config.SQLALCHEMY_TRACK_MODIFICATIONS
    
    # 初始化数据库
    db.init_app(app)
    
    # 创建数据库表
    with app.app_context():
        db.create_all()
    
    # 创建数据处理器和相关服务实例
    data_processor = DataProcessor(db.session)
    stock_scraper = StockScraper()
    news_scraper = NewsScraper()
    ml_predictor = StockPredictor(db.session)
    ai_integration = OllamaIntegration(db.session)
    visualizer = StockVisualizer()
    
    @app.route('/')
    def index():
        """主页"""
        return render_template('index.html')
    
    @app.route('/api/stock/<stock_code>')
    def get_stock_info(stock_code):
        """获取股票基本信息"""
        try:
            stock = db.session.query(Stock).filter(Stock.stock_code == stock_code).first()
            if stock:
                return jsonify({
                    'success': True,
                    'data': {
                        'stock_code': stock.stock_code,
                        'name': stock.name,
                        'industry': stock.industry,
                        'market': stock.market
                    }
                })
            else:
                return jsonify({'success': False, 'message': '未找到股票信息'}), 404
        except Exception as e:
            return jsonify({'success': False, 'message': str(e)}), 500
    
    @app.route('/api/stock/search', methods=['POST'])
    def search_stock():
        """搜索股票并获取数据"""
        try:
            data = request.get_json()
            stock_code = data.get('stock_code', '').strip().upper()
            
            # 验证股票代码格式
            if not validate_stock_code(stock_code):
                return jsonify({'success': False, 'message': '股票代码格式不正确，请使用格式：6位数字.交易所（如 000001.SZ）'}), 400
            
            # 检查股票是否已存在于数据库
            existing_stock = db.session.query(Stock).filter(Stock.stock_code == stock_code).first()
            
            if not existing_stock:
                # 如果数据库中不存在，则爬取数据
                stock_info = stock_scraper.get_stock_basic_info(stock_code)
                if not stock_info:
                    return jsonify({'success': False, 'message': '未找到该股票代码对应的信息'}), 404
                
                # 保存股票基本信息
                data_processor.save_stock_info(stock_info)
                
                # 获取并保存股票历史数据
                stock_data = stock_scraper.get_stock_data(stock_code)
                if not stock_data.empty:
                    data_processor.save_stock_data(stock_code, stock_data)
                
                # 获取并保存相关新闻
                news_data = news_scraper.get_stock_news(stock_code)
                if news_data:
                    cleaned_news = data_processor.clean_news_data(news_data)
                    data_processor.save_news_data(stock_code, cleaned_news)
                
                # 运行机器学习预测
                ml_results = ml_predictor.run_all_predictions(stock_code)
                
                # 生成AI分析
                ai_analysis = ai_integration.generate_stock_analysis(stock_code)
                
                # 基于预测结果生成见解
                ai_integration.generate_prediction_insights(stock_code, ml_results)
            else:
                # 如果股票已存在，更新数据
                stock_data = stock_scraper.get_stock_data(stock_code)
                if not stock_data.empty:
                    data_processor.save_stock_data(stock_code, stock_data)
                
                # 获取并保存相关新闻
                news_data = news_scraper.get_stock_news(stock_code)
                if news_data:
                    cleaned_news = data_processor.clean_news_data(news_data)
                    data_processor.save_news_data(stock_code, cleaned_news)
            
            return jsonify({
                'success': True,
                'message': '股票数据获取成功',
                'data': {
                    'stock_code': stock_code,
                    'name': existing_stock.name if existing_stock else stock_info['name']
                }
            })
        except Exception as e:
            return jsonify({'success': False, 'message': f'处理请求失败: {str(e)}'}), 500
    
    @app.route('/api/stock/<stock_code>/data')
    def get_stock_data(stock_code):
        """获取股票历史数据"""
        try:
            # 从数据库获取股票数据
            stock_data = db.session.query(StockData).filter(
                StockData.stock_code == stock_code
            ).order_by(StockData.trade_date.desc()).limit(100).all()
            
            data_list = []
            for data in stock_data:
                data_list.append({
                    'trade_date': data.trade_date.isoformat() if data.trade_date else None,
                    'open': float(data.open) if data.open else 0,
                    'high': float(data.high) if data.high else 0,
                    'low': float(data.low) if data.low else 0,
                    'close': float(data.close) if data.close else 0,
                    'volume': float(data.volume) if data.volume else 0,
                    'amount': float(data.amount) if data.amount else 0
                })
            
            return jsonify({
                'success': True,
                'data': data_list
            })
        except Exception as e:
            return jsonify({'success': False, 'message': str(e)}), 500
    
    @app.route('/api/stock/<stock_code>/news')
    def get_stock_news(stock_code):
        """获取股票相关新闻"""
        try:
            # 检查是否需要更新新闻（可选：比如只在数据为空或超过1小时没更新时才更新）
            existing_news = db.session.query(News).filter(News.stock_code == stock_code).first()
            
            # 如果没有现有新闻或需要更新，重新爬取
            if not existing_news:
                print(f"正在更新 {stock_code} 的新闻数据...")
                news_data = news_scraper.get_stock_news(stock_code)
                if news_data:
                    cleaned_news = data_processor.clean_news_data(news_data)
                    data_processor.save_news_data(stock_code, cleaned_news)
            
            # 获取数据库中的新闻数据，按发布日期降序排列
            news_data = db.session.query(News).filter(
                News.stock_code == stock_code
            ).order_by(News.publish_date.desc(), News.created_at.desc()).limit(20).all()
            
            news_list = []
            for news in news_data:
                news_list.append({
                    'id': news.id,
                    'title': news.title,
                    'content': news.content,
                    'url': news.url,
                    'publish_date': news.publish_date.isoformat() if news.publish_date else None,
                    'created_at': news.created_at.isoformat() if news.created_at else None
                })
            
            return jsonify({
                'success': True,
                'data': news_list
            })
        except Exception as e:
            return jsonify({'success': False, 'message': str(e)}), 500
    
    @app.route('/api/stock/<stock_code>/predictions')
    def get_predictions(stock_code):
        """获取股票预测结果"""
        try:
            predictions = db.session.query(Prediction).filter(
                Prediction.stock_code == stock_code
            ).order_by(Prediction.created_at.desc()).limit(10).all()
            
            predictions_list = []
            for pred in predictions:
                predictions_list.append({
                    'id': pred.id,
                    'prediction_type': pred.prediction_type,
                    'prediction_result': pred.prediction_result,
                    'confidence': float(pred.confidence) if pred.confidence else None,
                    'created_at': pred.created_at.isoformat() if pred.created_at else None
                })
            
            return jsonify({
                'success': True,
                'data': predictions_list
            })
        except Exception as e:
            return jsonify({'success': False, 'message': str(e)}), 500
    
    @app.route('/api/stock/<stock_code>/ai_analysis')
    def get_ai_analysis(stock_code):
        """获取AI分析结果"""
        try:
            analysis = db.session.query(AIAnalysis).filter(
                AIAnalysis.stock_code == stock_code
            ).order_by(AIAnalysis.created_at.desc()).limit(10).all()
            
            analysis_list = []
            for item in analysis:
                analysis_list.append({
                    'id': item.id,
                    'analysis_content': item.analysis_content,
                    'analysis_type': item.analysis_type,
                    'created_at': item.created_at.isoformat() if item.created_at else None
                })
            
            return jsonify({
                'success': True,
                'data': analysis_list
            })
        except Exception as e:
            return jsonify({'success': False, 'message': str(e)}), 500
    
    @app.route('/api/stock/<stock_code>/ai_analysis/generate', methods=['POST'])
    def generate_ai_analysis(stock_code):
        """生成特定类型的AI分析"""
        try:
            data = request.get_json()
            analysis_type = data.get('type', 'stock_analysis')  # 默认为股票分析
            
            if analysis_type == 'stock_analysis':
                analysis = ai_integration.generate_stock_analysis(stock_code)
            elif analysis_type == 'risk_analysis':
                analysis = ai_integration.generate_risk_analysis(stock_code)
            elif analysis_type == 'investment_advice':
                analysis = ai_integration.generate_investment_advice(stock_code)
            elif analysis_type == 'financial_summary':
                analysis = ai_integration.get_financial_summary(stock_code)
            else:
                return jsonify({'success': False, 'message': '不支持的分析类型'}), 400
            
            return jsonify({
                'success': True,
                'data': analysis
            })
        except Exception as e:
            return jsonify({'success': False, 'message': str(e)}), 500
    
    @app.route('/api/stock/<stock_code>/predict')
    def run_predictions(stock_code):
        """运行机器学习预测"""
        try:
            # 运行预测
            ml_results = ml_predictor.run_all_predictions(stock_code)
            
            # 保存预测结果到数据库
            for pred_type, result in ml_results.items():
                if 'error' not in result:
                    data_processor.save_prediction(
                        stock_code=stock_code,
                        prediction_type=pred_type,
                        prediction_result=result,  # 直接传递完整的结果对象，而不是str(result)
                        confidence=result.get('confidence')
                    )
            
            # 生成AI对预测结果的分析
            ai_integration.generate_prediction_insights(stock_code, ml_results)
            
            return jsonify({
                'success': True,
                'data': ml_results
            })
        except Exception as e:
            return jsonify({'success': False, 'message': str(e)}), 500
    
    @app.route('/api/chat', methods=['POST'])
    def chat():
        """AI对话接口"""
        try:
            data = request.get_json()
            user_input = data.get('message', '')
            stock_code = data.get('stock_code', None)
            
            if not user_input:
                return jsonify({'success': False, 'message': '请输入消息内容'}), 400
            
            response = ai_integration.chat_with_ai(user_input, stock_code)
            
            return jsonify({
                'success': True,
                'response': response
            })
        except Exception as e:
            return jsonify({'success': False, 'message': str(e)}), 500
    
    @app.route('/api/reset_chat', methods=['POST'])
    def reset_chat():
        """重置对话历史"""
        try:
            ai_integration.reset_conversation()
            return jsonify({'success': True, 'message': '对话历史已重置'})
        except Exception as e:
            return jsonify({'success': False, 'message': str(e)}), 500
    
    @app.route('/api/stock/<stock_code>/chart')
    def get_stock_chart(stock_code):
        """获取股票图表数据"""
        try:
            # 从数据库获取股票数据
            stock_data = db.session.query(StockData).filter(
                StockData.stock_code == stock_code
            ).order_by(StockData.trade_date).limit(100).all()
            
            if not stock_data:
                return jsonify({'success': False, 'message': '没有找到股票数据'}), 404
            
            # 提取数据
            dates = [data.trade_date.isoformat() for data in stock_data]
            opens = [float(data.open) for data in stock_data]
            highs = [float(data.high) for data in stock_data]
            lows = [float(data.low) for data in stock_data]
            closes = [float(data.close) for data in stock_data]
            volumes = [float(data.volume) for data in stock_data]
            
            chart_data = {
                'dates': dates,
                'opens': opens,
                'highs': highs,
                'lows': lows,
                'closes': closes,
                'volumes': volumes
            }
            
            return jsonify({
                'success': True,
                'data': chart_data
            })
        except Exception as e:
            return jsonify({'success': False, 'message': str(e)}), 500
    
    return app