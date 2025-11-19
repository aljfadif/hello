import smtplib
from datetime import date
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import Header

from flask import current_app

from ..models import LogisticsUser
from . import analytics as analytics_service


def generate_report_html() -> str:
    """生成数据分析报表的HTML内容"""
    today = date.today()
    overview = analytics_service.data_overview()
    today_rank = analytics_service.today_submission_rankings()
    lifetime_rank = analytics_service.lifetime_rankings()
    missing_counts = analytics_service.missing_submission_counts()
    
    # 获取当月登记记录
    registers = analytics_service.monthly_registers(today.year, today.month)
    
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <style>
            body {{
                font-family: Arial, sans-serif;
                line-height: 1.6;
                color: #333;
                max-width: 1200px;
                margin: 0 auto;
                padding: 20px;
            }}
            h1 {{
                color: #2c3e50;
                border-bottom: 3px solid #3498db;
                padding-bottom: 10px;
            }}
            h2 {{
                color: #34495e;
                margin-top: 30px;
                border-left: 4px solid #3498db;
                padding-left: 10px;
            }}
            .stats-grid {{
                display: grid;
                grid-template-columns: repeat(4, 1fr);
                gap: 15px;
                margin: 20px 0;
            }}
            .stat-card {{
                background: #f8f9fa;
                padding: 15px;
                border-radius: 5px;
                border-left: 4px solid #3498db;
            }}
            .stat-label {{
                font-size: 14px;
                color: #666;
                margin-bottom: 5px;
            }}
            .stat-value {{
                font-size: 24px;
                font-weight: bold;
                color: #2c3e50;
            }}
            table {{
                width: 100%;
                border-collapse: collapse;
                margin: 20px 0;
                background: white;
            }}
            th, td {{
                padding: 12px;
                text-align: left;
                border-bottom: 1px solid #ddd;
            }}
            th {{
                background-color: #3498db;
                color: white;
                font-weight: bold;
            }}
            tr:hover {{
                background-color: #f5f5f5;
            }}
            .report-date {{
                color: #666;
                font-size: 14px;
                margin-bottom: 20px;
            }}
        </style>
    </head>
    <body>
        <h1>车辆信息数据分析报表</h1>
        <div class="report-date">生成时间：{today.strftime('%Y年%m月%d日')}</div>
        
        <h2>数据概览</h2>
        <div class="stats-grid">
            <div class="stat-card">
                <div class="stat-label">物流员总数</div>
                <div class="stat-value">{overview['logistics_total']}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">车队总数</div>
                <div class="stat-value">{overview['fleet_total']}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">车辆总数</div>
                <div class="stat-value">{overview['vehicle_total']}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">司机总数</div>
                <div class="stat-value">{overview['driver_total']}</div>
            </div>
        </div>
        
        <h2>当日提交量排行</h2>
        <table>
            <thead>
                <tr>
                    <th>排名</th>
                    <th>物流员姓名</th>
                    <th>提交车辆数</th>
                </tr>
            </thead>
            <tbody>
    """
    
    if today_rank:
        for idx, row in enumerate(today_rank, 1):
            html += f"""
                <tr>
                    <td>{idx}</td>
                    <td>{row['name']}</td>
                    <td>{row['count']} 辆</td>
                </tr>
            """
    else:
        html += '<tr><td colspan="3" style="text-align: center;">暂无数据</td></tr>'
    
    html += """
            </tbody>
        </table>
        
        <h2>累计车队/车辆排行</h2>
        <table>
            <thead>
                <tr>
                    <th>排名</th>
                    <th>物流员姓名</th>
                    <th>车队数量</th>
                    <th>车辆数量</th>
                </tr>
            </thead>
            <tbody>
    """
    
    if lifetime_rank:
        for idx, row in enumerate(lifetime_rank, 1):
            html += f"""
                <tr>
                    <td>{idx}</td>
                    <td>{row['name']}</td>
                    <td>{row['fleet_total']} 队</td>
                    <td>{row['vehicle_total']} 辆</td>
                </tr>
            """
    else:
        html += '<tr><td colspan="4" style="text-align: center;">暂无数据</td></tr>'
    
    html += """
            </tbody>
        </table>
        
        <h2>未提交累计次数排行</h2>
        <table>
            <thead>
                <tr>
                    <th>排名</th>
                    <th>物流员姓名</th>
                    <th>累计次数</th>
                </tr>
            </thead>
            <tbody>
    """
    
    if missing_counts:
        for idx, row in enumerate(missing_counts, 1):
            html += f"""
                <tr>
                    <td>{idx}</td>
                    <td>{row['name']}</td>
                    <td>{row['count']} 次</td>
                </tr>
            """
    else:
        html += '<tr><td colspan="3" style="text-align: center;">暂无数据</td></tr>'
    
    html += f"""
            </tbody>
        </table>
        
        <h2>本月登记记录（{today.year}年{today.month:02d}月）</h2>
        <table>
            <thead>
                <tr>
                    <th>日期</th>
                    <th>物流员姓名</th>
                    <th>备注</th>
                </tr>
            </thead>
            <tbody>
    """
    
    if registers:
        for row in registers:
            html += f"""
                <tr>
                    <td>{row.register_date}</td>
                    <td>{row.user.name}</td>
                    <td>{row.note or '无备注'}</td>
                </tr>
            """
    else:
        html += '<tr><td colspan="3" style="text-align: center;">暂无登记记录</td></tr>'
    
    html += """
            </tbody>
        </table>
        
        <p style="margin-top: 30px; color: #666; font-size: 12px;">
            此报表由车辆信息收集平台自动生成
        </p>
    </body>
    </html>
    """
    
    return html


def send_analytics_report_to_all() -> tuple[bool, str]:
    """
    批量发送数据分析报表邮件给所有有邮箱的物流员
    
    Returns:
        (success: bool, message: str)
    """
    try:
        # 获取所有有邮箱的物流员
        users_with_email = LogisticsUser.query.filter(
            LogisticsUser.email.isnot(None),
            LogisticsUser.email != "",
            LogisticsUser.is_active == True
        ).all()
        
        if not users_with_email:
            return False, "没有找到配置了邮箱的物流员"
        
        # 获取邮件配置
        mail_server = current_app.config.get("MAIL_SERVER")
        mail_port = current_app.config.get("MAIL_PORT", 465)
        mail_use_tls = current_app.config.get("MAIL_USE_TLS", False)
        mail_use_ssl = current_app.config.get("MAIL_USE_SSL", True)
        mail_username = current_app.config.get("MAIL_USERNAME")
        mail_password = current_app.config.get("MAIL_PASSWORD")
        mail_sender = current_app.config.get("MAIL_DEFAULT_SENDER") or mail_username
        
        if not mail_username or not mail_password:
            return False, "邮件服务器配置不完整，请检查 MAIL_USERNAME 和 MAIL_PASSWORD 环境变量"
        
        # 生成报表HTML
        report_html = generate_report_html()
        
        # 获取收件人列表
        recipient_emails = [user.email for user in users_with_email]
        recipient_names = [user.name for user in users_with_email]
        
        # 创建SMTP连接
        if mail_use_ssl:
            server = smtplib.SMTP_SSL(mail_server, mail_port)
        else:
            server = smtplib.SMTP(mail_server, mail_port)
            if mail_use_tls:
                server.starttls()
        
        try:
            server.login(mail_username, mail_password)
            
            # 批量发送邮件
            success_count = 0
            failed_emails = []
            
            for email, name in zip(recipient_emails, recipient_names):
                try:
                    # 创建邮件
                    msg = MIMEMultipart("alternative")
                    msg["From"] = Header(mail_sender, "utf-8")
                    msg["To"] = Header(email, "utf-8")
                    msg["Subject"] = Header(f"车辆信息数据分析报表 - {date.today().strftime('%Y年%m月%d日')}", "utf-8")
                    
                    # 添加HTML内容
                    html_part = MIMEText(report_html, "html", "utf-8")
                    msg.attach(html_part)
                    
                    # 发送邮件
                    server.sendmail(mail_sender, email, msg.as_string())
                    success_count += 1
                except Exception as e:
                    failed_emails.append(f"{name}({email}): {str(e)}")
            
            server.quit()
            
            # 生成结果消息
            if success_count == len(recipient_emails):
                return True, f"报表已成功发送给 {success_count} 位物流员"
            elif success_count > 0:
                failed_info = "; ".join(failed_emails[:3])  # 只显示前3个失败信息
                if len(failed_emails) > 3:
                    failed_info += f" 等共 {len(failed_emails)} 个失败"
                return False, f"部分发送成功：{success_count}/{len(recipient_emails)} 成功。失败：{failed_info}"
            else:
                return False, f"发送失败：{'; '.join(failed_emails[:5])}"
                
        finally:
            try:
                server.quit()
            except:
                pass
        
    except smtplib.SMTPAuthenticationError:
        return False, "邮件服务器认证失败，请检查用户名和密码"
    except smtplib.SMTPException as e:
        return False, f"邮件发送失败：{str(e)}"
    except Exception as e:
        return False, f"发送报表时发生错误：{str(e)}"

