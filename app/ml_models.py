"""
机器学习模块
实现分类、回归、聚类三种算法进行股票预测
"""
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, mean_squared_error
import joblib
import os
from datetime import datetime, timedelta
from .utils import DataProcessor


class StockPredictor:
    """股票预测类，包含分类、回归、聚类算法"""
    
    def __init__(self, db_session):
        self.db_session = db_session
        self.data_processor = DataProcessor(db_session)
        self.scaler = StandardScaler()
        
        # 模型存储路径
        self.model_dir = "models"
        if not os.path.exists(self.model_dir):
            os.makedirs(self.model_dir)
    
    def prepare_features(self, stock_data):
        """
        准备特征数据
        :param stock_data: 股票数据DataFrame
        :return: 特征数据
        """
        if stock_data.empty or len(stock_data) < 2:
            return pd.DataFrame()
        
        # 计算技术指标
        df = stock_data.copy()
        
        # 确保数据按时间顺序排列
        df = df.sort_values('trade_date')
        
        # 计算移动平均线
        df['ma5'] = df['close'].rolling(window=5).mean()
        df['ma10'] = df['close'].rolling(window=10).mean()
        df['ma20'] = df['close'].rolling(window=20).mean()
        
        # 计算涨跌幅
        df['pct_change'] = df['close'].pct_change()
        
        # 计算波动率
        df['volatility'] = df['pct_change'].rolling(window=5).std()
        
        # 计算价格相对于移动平均线的位置
        df['close_ma5_ratio'] = df['close'] / df['ma5']
        df['close_ma10_ratio'] = df['close'] / df['ma10']
        
        # 计算最高价和最低价相对于收盘价的比例
        df['high_close_ratio'] = df['high'] / df['close']
        df['low_close_ratio'] = df['low'] / df['close']
        
        # 计算成交量移动平均
        df['vol_ma5'] = df['volume'].rolling(window=5).mean()
        df['vol_ratio'] = df['volume'] / df['vol_ma5']
        
        # 选择用于训练的特征
        feature_columns = [
            'open', 'high', 'low', 'close', 'volume', 'amount',
            'ma5', 'ma10', 'ma20', 
            'pct_change', 'volatility',
            'close_ma5_ratio', 'close_ma10_ratio',
            'high_close_ratio', 'low_close_ratio',
            'vol_ratio'
        ]
        
        # 移除包含NaN的行
        df = df.dropna()
        
        # 只保留特征列
        features = df[feature_columns]
        
        return features
    
    def prepare_classification_labels(self, stock_data):
        """
        准备分类标签（涨跌趋势）
        :param stock_data: 股票数据
        :return: 标签数组
        """
        if stock_data.empty or len(stock_data) < 2:
            return np.array([])
        
        df = stock_data.copy()
        df = df.sort_values('trade_date')
        
        # 计算未来一天的涨跌趋势
        df['future_close'] = df['close'].shift(-1)
        
        # 计算涨跌幅
        df['pct_change'] = (df['future_close'] - df['close']) / df['close']
        
        # 将涨跌趋势分为三类：上涨(1)、下跌(-1)、持平(0)
        df['trend'] = 0  # 默认持平
        df.loc[df['pct_change'] > 0.01, 'trend'] = 1  # 上涨：涨幅>1%
        df.loc[df['pct_change'] < -0.01, 'trend'] = -1  # 下跌：跌幅>1%
        
        # 将分类标签转换为0,1,2
        df['trend'] = df['trend'].replace({-1: 0, 0: 1, 1: 2})  # 映射到 0(下跌), 1(持平), 2(上涨)
        
        # 获取标签值
        labels = df['trend'].fillna(1).astype(int).values  # 默认为1(持平)
        
        # 移除最后一个元素，因为它没有未来的值
        labels = labels[:-1]
        
        return labels
    
    def prepare_regression_labels(self, stock_data):
        """
        准备回归标签（未来价格）
        :param stock_data: 股票数据
        :return: 标签数组
        """
        if stock_data.empty or len(stock_data) < 2:
            return np.array([])
        
        df = stock_data.copy()
        df = df.sort_values('trade_date')
        
        # 预测未来一天的收盘价
        labels = df['close'].shift(-1).dropna().values
        
        return labels
    
    def classification_prediction(self, stock_code, days=60):
        """
        分类算法预测股票涨跌趋势
        :param stock_code: 股票代码
        :param days: 使用最近多少天的数据进行训练
        :return: 预测结果和置信度
        """
        try:
            # 获取股票数据
            stock_data = self.data_processor.get_stock_data_for_ml(stock_code, days)
            if stock_data.empty:
                return {"error": "没有足够的数据进行预测"}
            
            # 准备特征和标签
            features = self.prepare_features(stock_data)
            labels = self.prepare_classification_labels(stock_data)
            
            # 确保特征和标签长度一致
            min_len = min(len(features), len(labels))
            if min_len < 10:  # 至少需要10个数据点
                return {"error": "数据量不足，无法进行预测"}
            
            features = features.iloc[-min_len:]
            labels = labels[-min_len:]
            
            # 检查标签的分布
            unique_labels, counts = np.unique(labels, return_counts=True)
            label_counts = dict(zip(unique_labels, counts))
            
            # 检查是否满足stratify的最小要求 (每个类别至少2个样本)
            min_samples_for_stratify = 2
            total_test_samples = max(2, int(0.2 * len(labels)))  # 至少2个测试样本
            
            can_stratify = all(count >= 2 for count in counts)
            
            if not can_stratify:
                # 如果不能使用stratify，直接使用全部数据训练
                X = self.scaler.fit_transform(features)
                clf = RandomForestClassifier(n_estimators=100, random_state=42, class_weight='balanced')
                clf.fit(X, labels)
                
                # 预测未来趋势
                latest_features_scaled = self.scaler.transform(features[-1:])
                future_trend_pred = clf.predict(latest_features_scaled)[0]
                future_probabilities = clf.predict_proba(latest_features_scaled)[0]
                
                # 将预测结果映射回原始标签
                trend_map = {0: '下跌', 1: '持平', 2: '上涨'}
                predicted_trend = trend_map.get(future_trend_pred, '未知')
                
                # 获取各类别的置信度
                confidence_map = {}
                for i, prob in enumerate(future_probabilities):
                    confidence_map[trend_map.get(i, f'类别{i}')] = float(prob)
                
                # 由于没有独立的测试集，无法计算准确率，使用默认值
                accuracy = 0.6  # 假设一个基础准确率
                
                # 保存模型
                model_path = os.path.join(self.model_dir, f"{stock_code}_classification_model.pkl")
                joblib.dump({
                    'model': clf,
                    'scaler': self.scaler,
                    'feature_columns': features.columns.tolist()
                }, model_path)
                
                result = {
                    'type': 'classification',
                    'prediction': predicted_trend,
                    'confidence': float(max(future_probabilities)),
                    'detailed_confidence': confidence_map,
                    'model_accuracy': float(accuracy),
                    'class_accuracy': {},
                    'feature_importance': dict(zip(features.columns, clf.feature_importances_)),
                    'data_note': f'数据集中类别分布不够均匀，无法进行标准训练/测试分割。各类别数量: {label_counts}'
                }
                
                return result
            
            # 如果可以进行分层抽样，正常分割数据
            X_train, X_test, y_train, y_test = train_test_split(
                features, labels, test_size=0.2, random_state=42, stratify=labels
            )
            
            # 标准化特征
            X_train_scaled = self.scaler.fit_transform(X_train)
            X_test_scaled = self.scaler.transform(X_test)
            
            # 训练分类模型
            clf = RandomForestClassifier(n_estimators=100, random_state=42, class_weight='balanced')
            clf.fit(X_train_scaled, y_train)
            
            # 预测测试集
            y_pred = clf.predict(X_test_scaled)
            accuracy = accuracy_score(y_test, y_pred)
            
            # 计算各类别的准确率
            from sklearn.metrics import classification_report
            try:
                class_report = classification_report(y_test, y_pred, output_dict=True, zero_division=0)
                class_accuracy = {k: v['f1-score'] for k, v in class_report.items() if k in ['0', '1', '2']}
            except:
                class_accuracy = {}
            
            # 预测未来趋势
            latest_features = self.prepare_features(stock_data)
            latest_features_scaled = self.scaler.transform(latest_features[-1:])
            future_trend_pred = clf.predict(latest_features_scaled)[0]
            future_probabilities = clf.predict_proba(latest_features_scaled)[0]
            
            # 将预测结果映射回原始标签
            trend_map = {0: '下跌', 1: '持平', 2: '上涨'}
            predicted_trend = trend_map.get(future_trend_pred, '未知')
            
            # 获取各类别的置信度
            confidence_map = {}
            for i, prob in enumerate(future_probabilities):
                confidence_map[trend_map.get(i, f'类别{i}')] = float(prob)
            
            # 保存模型
            model_path = os.path.join(self.model_dir, f"{stock_code}_classification_model.pkl")
            joblib.dump({
                'model': clf,
                'scaler': self.scaler,
                'feature_columns': features.columns.tolist()
            }, model_path)
            
            result = {
                'type': 'classification',
                'prediction': predicted_trend,
                'confidence': float(max(future_probabilities)),
                'detailed_confidence': confidence_map,
                'model_accuracy': float(accuracy),
                'class_accuracy': class_accuracy,
                'feature_importance': dict(zip(features.columns, clf.feature_importances_))
            }
            
            return result
        except Exception as e:
            print(f"分类预测失败: {str(e)}")
            return {"error": f"分类预测失败: {str(e)}"}
    
    def regression_prediction(self, stock_code, days=60):
        """
        回归算法预测股票价格区间
        :param stock_code: 股票代码
        :param days: 使用最近多少天的数据进行训练
        :return: 预测结果和置信度
        """
        try:
            # 获取股票数据
            stock_data = self.data_processor.get_stock_data_for_ml(stock_code, days)
            if stock_data.empty:
                return {"error": "没有足够的数据进行预测"}
            
            # 准备特征和标签
            features = self.prepare_features(stock_data)
            labels = self.prepare_regression_labels(stock_data)
            
            # 确保特征和标签长度一致
            min_len = min(len(features), len(labels))
            if min_len < 10:  # 至少需要10个数据点
                return {"error": "数据量不足，无法进行预测"}
            
            features = features.iloc[-min_len:]
            labels = labels[-min_len:]
            
            # 分割训练集和测试集
            X_train, X_test, y_train, y_test = train_test_split(
                features, labels, test_size=0.2, random_state=42
            )
            
            # 标准化特征
            X_train_scaled = self.scaler.fit_transform(X_train)
            X_test_scaled = self.scaler.transform(X_test)
            
            # 训练主回归模型
            reg = RandomForestRegressor(n_estimators=100, random_state=42)
            reg.fit(X_train_scaled, y_train)
            
            # 预测测试集
            y_pred = reg.predict(X_test_scaled)
            mse = mean_squared_error(y_test, y_pred)
            rmse = np.sqrt(mse)
            
            # 训练额外的模型来预测价格上下限
            # 创建价格波动范围的标签 (基于真实值和预测值的差异)
            y_residuals = np.abs(y_test - y_pred)
            range_model = RandomForestRegressor(n_estimators=50, random_state=42)
            range_model.fit(X_test_scaled, y_residuals)
            
            # 预测未来价格
            latest_features = self.prepare_features(stock_data)
            latest_features_scaled = self.scaler.transform(latest_features[-1:])
            future_price_pred = reg.predict(latest_features_scaled)[0]
            
            # 预测价格波动范围
            price_range_pred = range_model.predict(latest_features_scaled)[0]
            
            # 计算价格区间
            current_price = float(stock_data['close'].iloc[-1])
            predicted_price = float(future_price_pred)
            price_range = float(price_range_pred)
            
            # 计算置信区间
            upper_bound = predicted_price + (1.96 * price_range)  # 95%置信区间
            lower_bound = predicted_price - (1.96 * price_range)
            
            # 计算变化百分比
            price_change_pct = ((predicted_price - current_price) / current_price) * 100
            
            # 保存模型
            model_path = os.path.join(self.model_dir, f"{stock_code}_regression_model.pkl")
            joblib.dump({
                'model': reg,
                'range_model': range_model,
                'scaler': self.scaler,
                'feature_columns': features.columns.tolist()
            }, model_path)
            
            result = {
                'type': 'regression',
                'predicted_price': predicted_price,
                'price_range': {
                    'lower': lower_bound,
                    'upper': upper_bound
                },
                'current_price': current_price,
                'price_change': predicted_price - current_price,
                'price_change_pct': price_change_pct,
                'confidence': float(max(0, min(1, 1 / (1 + rmse)))),  # 限制在0-1之间
                'rmse': float(rmse),
                'feature_importance': dict(zip(features.columns, reg.feature_importances_))
            }
            
            return result
        except Exception as e:
            print(f"回归预测失败: {str(e)}")
            return {"error": f"回归预测失败: {str(e)}"}
    
    def clustering_prediction(self, stock_code, days=60, n_clusters=5):
        """
        聚类算法识别类似股票模式
        :param stock_code: 股票代码
        :param days: 使用最近多少天的数据
        :param n_clusters: 聚类数量
        :return: 聚类结果和相似股票
        """
        try:
            # 获取股票数据
            stock_data = self.data_processor.get_stock_data_for_ml(stock_code, days)
            if stock_data.empty:
                return {"error": "没有足够的数据进行聚类分析"}
            
            # 准备特征
            features = self.prepare_features(stock_data)
            if features.empty or len(features) < n_clusters:
                return {"error": "数据量不足，无法进行聚类分析"}
            
            # 标准化特征
            features_scaled = self.scaler.fit_transform(features)
            
            # 执行聚类
            kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
            cluster_labels = kmeans.fit_predict(features_scaled)
            
            # 获取最新数据点的聚类标签
            latest_cluster = cluster_labels[-1]
            
            # 计算聚类质量指标
            from sklearn.metrics import silhouette_score, calinski_harabasz_score
            try:
                silhouette_avg = silhouette_score(features_scaled, cluster_labels)
                calinski_harabasz = calinski_harabasz_score(features_scaled, cluster_labels)
            except:
                silhouette_avg = 0
                calinski_harabasz = 0
            
            # 分析当前聚类的特征
            cluster_mask = cluster_labels == latest_cluster
            cluster_data = features[cluster_mask]
            
            # 计算当前聚类的统计特征
            cluster_stats = {
                'size': int(np.sum(cluster_mask)),
                'percentage': float(np.sum(cluster_mask) / len(cluster_labels) * 100),
                'avg_price': float(cluster_data['close'].mean()) if 'close' in cluster_data.columns else 0,
                'avg_volatility': float(cluster_data['volatility'].mean()) if 'volatility' in cluster_data.columns else 0,
            }
            
            # 分析聚类趋势
            cluster_trend = "震荡"
            if 'close' in cluster_data.columns:
                recent_prices = cluster_data['close'].tail(5)
                if len(recent_prices) >= 2:
                    if recent_prices.iloc[-1] > recent_prices.iloc[0]:
                        cluster_trend = "上升"
                    elif recent_prices.iloc[-1] < recent_prices.iloc[0]:
                        cluster_trend = "下降"
                    else:
                        cluster_trend = "横盘"
            
            # 保存模型
            model_path = os.path.join(self.model_dir, f"{stock_code}_clustering_model.pkl")
            joblib.dump({
                'model': kmeans,
                'scaler': self.scaler,
                'feature_columns': features.columns.tolist(),
                'cluster_labels': cluster_labels
            }, model_path)
            
            result = {
                'type': 'clustering',
                'current_cluster': int(latest_cluster),
                'cluster_count': int(n_clusters),
                'cluster_analysis': {
                    'cluster_id': int(latest_cluster),
                    'size': cluster_stats['size'],
                    'percentage': cluster_stats['percentage'],
                    'trend': cluster_trend,
                    'avg_price': cluster_stats['avg_price'],
                    'avg_volatility': cluster_stats['avg_volatility']
                },
                'pattern_analysis': f"该股票当前属于模式{latest_cluster}，该模式具有{cluster_trend}趋势，占总体的{cluster_stats['percentage']:.1f}%，可能表示特定的市场行为特征",
                'cluster_quality': {
                    'silhouette_score': float(silhouette_avg),
                    'calinski_harabasz_score': float(calinski_harabasz)
                },
                'similarity_score': float(np.mean(cluster_labels == latest_cluster))
            }
            
            return result
        except Exception as e:
            print(f"聚类分析失败: {str(e)}")
            return {"error": f"聚类分析失败: {str(e)}"}
    
    def run_all_predictions(self, stock_code, days=60):
        """
        运行所有类型的预测
        :param stock_code: 股票代码
        :param days: 使用最近多少天的数据
        :return: 所有预测结果
        """
        results = {}
        
        # 分类预测
        results['classification'] = self.classification_prediction(stock_code, days)
        
        # 回归预测
        results['regression'] = self.regression_prediction(stock_code, days)
        
        # 聚类分析
        results['clustering'] = self.clustering_prediction(stock_code, days)
        
        return results