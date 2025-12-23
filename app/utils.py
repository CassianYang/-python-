"""
数据处理和存储模块
处理爬取的数据并将其存储到数据库
"""
from .models import Stock, StockData, News, Prediction, AIAnalysis
from .database import db
from datetime import datetime
import pandas as pd
import json


class DataProcessor:
    """数据处理类"""
    
    def __init__(self, db_session):
        self.db_session = db_session
    
    def clean_stock_data(self, raw_data):
        """
        清洗股票数据
        :param raw_data: 原始股票数据DataFrame
        :return: 清洗后的数据
        """
        if raw_data.empty:
            return raw_data
        
        # 处理缺失值
        raw_data = raw_data.fillna(0)
        
        # 确保数值列是正确的数据类型
        numeric_columns = ['open', 'high', 'low', 'close', 'volume', 'amount']
        for col in numeric_columns:
            if col in raw_data.columns:
                raw_data[col] = pd.to_numeric(raw_data[col], errors='coerce')
        
        # 移除重复数据
        raw_data = raw_data.drop_duplicates(subset=['trade_date'], keep='first')
        
        # 按日期排序
        raw_data = raw_data.sort_values('trade_date', ascending=False)
        
        return raw_data
    
    def clean_news_data(self, raw_news):
        """
        清洗新闻数据
        :param raw_news: 原始新闻数据列表
        :return: 清洗后的新闻数据列表
        """
        cleaned_news = []
        
        for news_item in raw_news:
            # 确保必要字段存在
            if 'title' not in news_item or not news_item['title']:
                continue
                
            # 清理标题和内容
            title = news_item.get('title', '').strip()
            content = news_item.get('content', '').strip()
            url = news_item.get('url', '').strip()
            publish_date = news_item.get('publish_date')
            
            # 限制内容长度
            if len(content) > 1000:
                content = content[:1000] + '...'
            
            cleaned_news.append({
                'title': title,
                'content': content,
                'url': url,
                'publish_date': publish_date
            })
        
        return cleaned_news
    
    def save_stock_info(self, stock_info):
        """
        保存股票基本信息到数据库
        :param stock_info: 股票信息字典
        """
        try:
            # 检查股票是否已存在
            existing_stock = self.db_session.query(Stock).filter(Stock.stock_code == stock_info['stock_code']).first()
            
            if existing_stock:
                # 更新现有记录
                existing_stock.name = stock_info['name']
                existing_stock.industry = stock_info['industry']
                existing_stock.market = stock_info['market']
            else:
                # 创建新记录
                new_stock = Stock(
                    stock_code=stock_info['stock_code'],
                    name=stock_info['name'],
                    industry=stock_info['industry'],
                    market=stock_info['market']
                )
                self.db_session.add(new_stock)
            
            self.db_session.commit()
            print(f"股票信息已保存: {stock_info['stock_code']}")
        except Exception as e:
            print(f"保存股票信息失败: {str(e)}")
            self.db_session.rollback()
    
    def save_stock_data(self, stock_code, stock_data):
        """
        保存股票历史数据到数据库
        :param stock_code: 股票代码
        :param stock_data: 股票历史数据DataFrame
        """
        try:
            for _, row in stock_data.iterrows():
                # 检查数据是否已存在
                existing_data = self.db_session.query(StockData).filter(
                    StockData.stock_code == stock_code,
                    StockData.trade_date == row['trade_date']
                ).first()
                
                if existing_data:
                    # 更新现有记录
                    existing_data.open = float(row['open']) if pd.notna(row['open']) else 0
                    existing_data.high = float(row['high']) if pd.notna(row['high']) else 0
                    existing_data.low = float(row['low']) if pd.notna(row['low']) else 0
                    existing_data.close = float(row['close']) if pd.notna(row['close']) else 0
                    existing_data.volume = float(row['vol']) if pd.notna(row['vol']) else 0
                    existing_data.amount = float(row['amount']) if pd.notna(row['amount']) else 0
                else:
                    # 创建新记录
                    new_stock_data = StockData(
                        stock_code=stock_code,
                        trade_date=row['trade_date'],
                        open=float(row['open']) if pd.notna(row['open']) else 0,
                        high=float(row['high']) if pd.notna(row['high']) else 0,
                        low=float(row['low']) if pd.notna(row['low']) else 0,
                        close=float(row['close']) if pd.notna(row['close']) else 0,
                        volume=float(row['vol']) if pd.notna(row['vol']) else 0,
                        amount=float(row['amount']) if pd.notna(row['amount']) else 0
                    )
                    self.db_session.add(new_stock_data)
            
            self.db_session.commit()
            print(f"股票数据已保存: {stock_code}, 共{len(stock_data)}条记录")
        except Exception as e:
            print(f"保存股票数据失败: {str(e)}")
            self.db_session.rollback()
    
    def save_news_data(self, stock_code, news_data):
        """
        保存新闻数据到数据库
        :param stock_code: 股票代码
        :param news_data: 新闻数据列表
        """
        try:
            saved_count = 0
            for news_item in news_data:
                # 检查新闻是否已存在（基于标题和URL）
                existing_news = self.db_session.query(News).filter(
                    News.stock_code == stock_code,
                    News.title == news_item['title']
                ).first()
                
                # 如果标题相同，再检查URL是否也相同（进一步确认是重复新闻）
                if existing_news and news_item['url'] and existing_news.url == news_item['url']:
                    # 新闻已存在，跳过
                    continue
                else:
                    # 检查是否只是标题相同但URL不同（可能是不同来源的相同新闻）
                    # 或者URL相同但标题略有不同的情况
                    url_exists = None
                    if news_item['url']:
                        url_exists = self.db_session.query(News).filter(
                            News.stock_code == stock_code,
                            News.url == news_item['url']
                        ).first()
                    
                    if not url_exists:  # 如果URL不存在，则保存新闻
                        new_news = News(
                            stock_code=stock_code,
                            title=news_item['title'],
                            content=news_item['content'],
                            url=news_item['url'],
                            publish_date=news_item['publish_date'] or datetime.now().date()
                        )
                        self.db_session.add(new_news)
                        saved_count += 1
            
            self.db_session.commit()
            print(f"新闻数据已保存: {stock_code}, 新增{saved_count}条新闻，共尝试保存{len(news_data)}条")
        except Exception as e:
            print(f"保存新闻数据失败: {str(e)}")
            self.db_session.rollback()
    
    def save_prediction(self, stock_code, prediction_type, prediction_result, confidence=None):
        """
        保存预测结果到数据库
        :param stock_code: 股票代码
        :param prediction_type: 预测类型
        :param prediction_result: 预测结果
        :param confidence: 置信度
        """
        try:
            # 如果预测结果是字典类型，将其转换为JSON字符串
            if isinstance(prediction_result, dict):
                prediction_result_str = json.dumps(prediction_result, default=str, ensure_ascii=False)
            else:
                prediction_result_str = str(prediction_result)
            
            # 提取置信度，如果prediction_result是字典且包含confidence字段
            final_confidence = confidence
            if isinstance(prediction_result, dict) and 'confidence' in prediction_result:
                result_conf = prediction_result.get('confidence')
                if result_conf is not None and final_confidence is None:
                    final_confidence = result_conf
            
            new_prediction = Prediction(
                stock_code=stock_code,
                prediction_type=prediction_type,
                prediction_result=prediction_result_str,
                confidence=final_confidence
            )
            self.db_session.add(new_prediction)
            self.db_session.commit()
            print(f"预测结果已保存: {stock_code}, 类型: {prediction_type}")
        except Exception as e:
            print(f"保存预测结果失败: {str(e)}")
            self.db_session.rollback()
    
    def save_ai_analysis(self, stock_code, analysis_content, analysis_type=None):
        """
        保存AI分析结果到数据库
        :param stock_code: 股票代码
        :param analysis_content: 分析内容
        :param analysis_type: 分析类型
        """
        try:
            new_analysis = AIAnalysis(
                stock_code=stock_code,
                analysis_content=analysis_content,
                analysis_type=analysis_type
            )
            self.db_session.add(new_analysis)
            self.db_session.commit()
            print(f"AI分析结果已保存: {stock_code}")
        except Exception as e:
            print(f"保存AI分析结果失败: {str(e)}")
            self.db_session.rollback()
    
    def get_stock_data_for_ml(self, stock_code, days=30):
        """
        为机器学习获取股票数据
        :param stock_code: 股票代码
        :param days: 获取最近多少天的数据
        :return: 用于机器学习的数据
        """
        try:
            from sqlalchemy import desc
            stock_data = self.db_session.query(StockData).filter(
                StockData.stock_code == stock_code
            ).order_by(desc(StockData.trade_date)).limit(days).all()
            
            # 转换为DataFrame
            data_list = []
            for data in stock_data:
                data_list.append({
                    'trade_date': data.trade_date,
                    'open': data.open,
                    'high': data.high,
                    'low': data.low,
                    'close': data.close,
                    'volume': data.volume,
                    'amount': data.amount
                })
            
            df = pd.DataFrame(data_list)
            return df
        except Exception as e:
            print(f"获取机器学习数据失败: {str(e)}")
            return pd.DataFrame()
    
    def get_news_for_ml(self, stock_code, days=30):
        """
        为机器学习获取新闻数据
        :param stock_code: 股票代码
        :param days: 获取最近多少天的数据
        :return: 用于机器学习的新闻数据
        """
        try:
            from datetime import datetime, timedelta
            from sqlalchemy import desc
            start_date = datetime.now() - timedelta(days=days)
            
            news_data = self.db_session.query(News).filter(
                News.stock_code == stock_code,
                News.created_at >= start_date
            ).order_by(desc(News.created_at)).all()
            
            news_list = []
            for news in news_data:
                news_list.append({
                    'title': news.title,
                    'content': news.content,
                    'publish_date': news.publish_date
                })
            
            return news_list
        except Exception as e:
            print(f"获取新闻机器学习数据失败: {str(e)}")
            return []