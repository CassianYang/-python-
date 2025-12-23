"""
数据可视化模块
用于生成股票数据图表
"""
import plotly.graph_objs as go
import plotly.offline as pyo
import pandas as pd
from datetime import datetime
import json


class StockVisualizer:
    """股票数据可视化类"""
    
    def __init__(self):
        pass
    
    def create_candlestick_chart(self, dates, opens, highs, lows, closes, title="股票K线图"):
        """
        创建K线图
        :param dates: 日期列表
        :param opens: 开盘价列表
        :param highs: 最高价列表
        :param lows: 最低价列表
        :param closes: 收盘价列表
        :param title: 图表标题
        :return: K线图HTML
        """
        try:
            fig = go.Figure(data=go.Candlestick(
                x=dates,
                open=opens,
                high=highs,
                low=lows,
                close=closes,
                name="K线"
            ))
            
            fig.update_layout(
                title=title,
                xaxis_title="日期",
                yaxis_title="价格",
                xaxis_rangeslider_visible=False,
                height=500
            )
            
            # 返回图表的HTML字符串
            chart_html = pyo.plot(fig, output_type='div', include_plotlyjs=False)
            return chart_html
        except Exception as e:
            print(f"创建K线图失败: {str(e)}")
            return "<p>图表生成失败</p>"
    
    def create_line_chart(self, dates, values, title="趋势图", y_title="值"):
        """
        创建折线图
        :param dates: 日期列表
        :param values: 值列表
        :param title: 图表标题
        :param y_title: Y轴标题
        :return: 折线图HTML
        """
        try:
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=dates,
                y=values,
                mode='lines',
                name='价格趋势',
                line=dict(color='#1f77b4')
            ))
            
            fig.update_layout(
                title=title,
                xaxis_title="日期",
                yaxis_title=y_title,
                height=400
            )
            
            chart_html = pyo.plot(fig, output_type='div', include_plotlyjs=False)
            return chart_html
        except Exception as e:
            print(f"创建折线图失败: {str(e)}")
            return "<p>图表生成失败</p>"
    
    def create_volume_chart(self, dates, volumes, title="成交量图"):
        """
        创建成交量图
        :param dates: 日期列表
        :param volumes: 成交量列表
        :param title: 图表标题
        :return: 成交量图HTML
        """
        try:
            fig = go.Figure()
            fig.add_trace(go.Bar(
                x=dates,
                y=volumes,
                name='成交量',
                marker_color='rgba(31, 119, 180, 0.7)'
            ))
            
            fig.update_layout(
                title=title,
                xaxis_title="日期",
                yaxis_title="成交量",
                height=300
            )
            
            chart_html = pyo.plot(fig, output_type='div', include_plotlyjs=False)
            return chart_html
        except Exception as e:
            print(f"创建成交量图失败: {str(e)}")
            return "<p>图表生成失败</p>"
    
    def create_price_change_chart(self, dates, closes, title="价格涨跌幅图"):
        """
        创建价格涨跌幅图
        :param dates: 日期列表
        :param closes: 收盘价列表
        :param title: 图表标题
        :return: 涨跌幅图HTML
        """
        try:
            # 计算涨跌幅
            closes_series = pd.Series(closes)
            price_changes = closes_series.pct_change().tolist()
            # 第一个值设为0
            price_changes[0] = 0
            
            # 设置颜色：上涨为绿色，下跌为红色
            colors = ['green' if x >= 0 else 'red' for x in price_changes]
            
            fig = go.Figure()
            fig.add_trace(go.Bar(
                x=dates,
                y=price_changes,
                name='涨跌幅',
                marker_color=colors
            ))
            
            fig.update_layout(
                title=title,
                xaxis_title="日期",
                yaxis_title="涨跌幅",
                height=300
            )
            
            # 添加零轴线
            fig.add_hline(y=0, line_dash="dash", line_color="black")
            
            chart_html = pyo.plot(fig, output_type='div', include_plotlyjs=False)
            return chart_html
        except Exception as e:
            print(f"创建涨跌幅图失败: {str(e)}")
            return "<p>图表生成失败</p>"
    
    def create_combined_chart(self, chart_data):
        """
        创建组合图表（K线图+成交量图）
        :param chart_data: 图表数据字典，包含dates, opens, highs, lows, closes, volumes
        :return: 组合图表HTML
        """
        try:
            # 创建子图
            from plotly.subplots import make_subplots
            
            fig = make_subplots(
                rows=2, cols=1,
                shared_xaxes=True,
                vertical_spacing=0.05,
                row_heights=[0.7, 0.3],
                subplot_titles=('价格', '成交量')
            )
            
            # 添加K线图
            fig.add_trace(
                go.Candlestick(
                    x=chart_data['dates'],
                    open=chart_data['opens'],
                    high=chart_data['highs'],
                    low=chart_data['lows'],
                    close=chart_data['closes'],
                    name="K线"
                ),
                row=1, col=1
            )
            
            # 添加成交量图
            fig.add_trace(
                go.Bar(
                    x=chart_data['dates'],
                    y=chart_data['volumes'],
                    name='成交量',
                    marker_color='rgba(31, 119, 180, 0.7)'
                ),
                row=2, col=1
            )
            
            fig.update_layout(
                title="股票数据组合图",
                xaxis_title="日期",
                height=600
            )
            
            # 隐藏第二个子图的x轴标题，因为共享x轴
            fig.update_xaxes(title_text="", row=2, col=1)
            
            chart_html = pyo.plot(fig, output_type='div', include_plotlyjs=False)
            return chart_html
        except Exception as e:
            print(f"创建组合图表失败: {str(e)}")
            return "<p>图表生成失败</p>"
    
    def get_chart_json(self, dates, opens, highs, lows, closes):
        """
        返回图表数据的JSON格式，用于前端动态渲染
        :param dates: 日期列表
        :param opens: 开盘价列表
        :param highs: 最高价列表
        :param lows: 最低价列表
        :param closes: 收盘价列表
        :return: JSON格式的图表数据
        """
        try:
            chart_data = {
                "dates": dates,
                "opens": opens,
                "highs": highs,
                "lows": lows,
                "closes": closes
            }
            return json.dumps(chart_data)
        except Exception as e:
            print(f"生成图表JSON失败: {str(e)}")
            return json.dumps({})