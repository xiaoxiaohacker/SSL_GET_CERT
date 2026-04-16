import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import json
import threading
import ssl
import socket
from datetime import datetime
from urllib.parse import urlparse
import os
import sys
# 从dotenv导入必要的函数
from dotenv import load_dotenv, set_key

def set_playwright_browsers_path():
    """设置 Playwright 浏览器路径（适配打包后环境）"""
    if getattr(sys, 'frozen', False):
        # 打包后运行：浏览器在临时目录 sys._MEIPASS 下的 ms-playwright 文件夹
        base_path = sys._MEIPASS
    else:
        # 开发环境：假设浏览器放在项目根目录下的 browsers/ms-playwright
        base_path = os.path.dirname(os.path.abspath(__file__))
    browsers_dir = os.path.join(base_path, 'ms-playwright')
    os.environ['PLAYWRIGHT_BROWSERS_PATH'] = browsers_dir

# 立即执行
set_playwright_browsers_path()

class SSLGetCertApp:
    def __init__(self, root):
        self.root = root
        self.root.title("SSL证书获取与管理系统")
        self.root.geometry("1200x800")
        
        # 创建状态变量（用于所有页面的状态显示）
        self.status_var = tk.StringVar(value="就绪")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        
        # 创建主框架 - 左右结构
        self.create_main_layout()
        
        # 当前显示的页面
        self.current_page = None
        
        # 显示主页
        self.show_home_page()
        
    def create_main_layout(self):
        """创建左右结构的主布局"""
        # 主容器
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 左侧菜单栏
        self.create_menu_bar(main_frame)
        
        # 右侧内容区域
        self.content_frame = ttk.Frame(main_frame)
        self.content_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))
        
    def create_menu_bar(self, parent):
        """创建左侧菜单栏"""
        menu_frame = ttk.Frame(parent, width=220)  # 稍微增加宽度
        menu_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 5))
        menu_frame.pack_propagate(False)  # 固定宽度
        
        # 菜单标题
        title_label = ttk.Label(
            menu_frame, 
            text="SSL证书监控系统", 
            font=("微软雅黑", 12, "bold"),
            anchor=tk.CENTER
        )
        title_label.pack(pady=(15, 20), fill=tk.X)
        
        # 数据管理分组
        data_group = ttk.LabelFrame(menu_frame, text="数据管理", padding=5)
        data_group.pack(fill=tk.X, padx=10, pady=(0, 10))
        
        data_buttons = [
            ("学校管理", self.show_school_management),
            ("政企管理", self.show_enterprise_management),
            ("合作单位管理", self.show_partner_management),
        ]
        
        for text, command in data_buttons:
            btn = ttk.Button(data_group, text=text, command=command, style="Menu.TButton")
            btn.pack(fill=tk.X, pady=2)
            
        # 监控管理分组
        monitor_group = ttk.LabelFrame(menu_frame, text="监控管理", padding=5)
        monitor_group.pack(fill=tk.X, padx=10, pady=(0, 10))
        
        monitor_buttons = [
            ("SSL证书管理", self.show_ssl_management),
        ]
        
        for text, command in monitor_buttons:
            btn = ttk.Button(monitor_group, text=text, command=command, style="Menu.TButton")
            btn.pack(fill=tk.X, pady=2)
            
        # 系统设置分组
        config_group = ttk.LabelFrame(menu_frame, text="系统设置", padding=5)
        config_group.pack(fill=tk.X, padx=10, pady=(0, 10))
        
        config_buttons = [
            ("配置管理", self.show_config_management),
        ]
        
        for text, command in config_buttons:
            btn = ttk.Button(config_group, text=text, command=command, style="Menu.TButton")
            btn.pack(fill=tk.X, pady=2)
            
        # 主页按钮（放在底部）
        home_btn = ttk.Button(menu_frame, text="🏠 主页", command=self.show_home_page, style="Home.TButton")
        home_btn.pack(fill=tk.X, padx=10, pady=(0, 15))
        
        # 底部信息
        info_label = ttk.Label(
            menu_frame, 
            text="SSL证书监控工具\nv1.0", 
            font=("微软雅黑", 8),
            foreground="gray"
        )
        info_label.pack(side=tk.BOTTOM, pady=10)
        
        # 配置自定义样式
        style = ttk.Style()
        style.configure("Menu.TButton", padding=6)
        style.configure("Home.TButton", padding=8, font=("微软雅黑", 10, "bold"))
        
    def show_config_management(self):
        """显示配置管理页面"""
        self.clear_content()
        self.current_page = "config_management"
        
        # 标题
        title_label = ttk.Label(
            self.content_frame, 
            text="API配置管理", 
            font=("微软雅黑", 14, "bold")
        )
        title_label.pack(pady=10)
        
        # 配置表单区域
        form_frame = ttk.LabelFrame(self.content_frame, text="DashScope API配置")
        form_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # 加载当前配置
        if os.path.exists(".env"):
            load_dotenv(".env", override=True)
        else:
            # 创建默认.env文件
            with open(".env", 'w', encoding='utf-8') as f:
                f.write("# DashScope API 配置\nDASHSCOPE_API_KEY=\n")
            load_dotenv(".env", override=True)
            
        # API密钥输入框
        ttk.Label(form_frame, text="DashScope API密钥:").grid(row=0, column=0, sticky=tk.W, padx=10, pady=10)
        
        self.api_key_var = tk.StringVar(value=os.getenv("DASHSCOPE_API_KEY", ""))
        self.api_key_entry = ttk.Entry(form_frame, textvariable=self.api_key_var, width=50, show="*")
        self.api_key_entry.grid(row=0, column=1, padx=10, pady=10, sticky=tk.EW)
        
        # 显示/隐藏密钥按钮
        def toggle_show_api_key():
            if self.api_key_entry.cget("show") == "*":
                self.api_key_entry.config(show="")
                show_btn.config(text="隐藏密钥")
            else:
                self.api_key_entry.config(show="*")
                show_btn.config(text="显示密钥")
                
        show_btn = ttk.Button(form_frame, text="显示密钥", command=toggle_show_api_key)
        show_btn.grid(row=0, column=2, padx=10, pady=10)
        
        # 模型选择
        ttk.Label(form_frame, text="Qwen模型:").grid(row=1, column=0, sticky=tk.W, padx=10, pady=10)
        self.model_var = tk.StringVar(value=os.getenv("QWEN_MODEL", "qwen3.6-plus"))
        model_combo = ttk.Combobox(form_frame, textvariable=self.model_var, 
                                  values=["qwen3.6-plus", "qwen-max", "qwen-plus", "qwen-turbo"],
                                  state="readonly", width=47)
        model_combo.grid(row=1, column=1, padx=10, pady=10, sticky=tk.EW)
        
        # Base URL配置
        ttk.Label(form_frame, text="Base URL:").grid(row=2, column=0, sticky=tk.W, padx=10, pady=10)
        self.base_url_var = tk.StringVar(value=os.getenv("DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"))
        base_url_entry = ttk.Entry(form_frame, textvariable=self.base_url_var, width=50)
        base_url_entry.grid(row=2, column=1, padx=10, pady=10, sticky=tk.EW)
        
        # 配置按钮区域
        button_frame = ttk.Frame(self.content_frame)
        button_frame.pack(fill=tk.X, padx=20, pady=10)
        
        def save_config():
            """保存配置到.env文件"""
            try:
                from dotenv import set_key
                # 保存API密钥
                set_key(".env", "DASHSCOPE_API_KEY", self.api_key_var.get())
                # 保存模型
                set_key(".env", "QWEN_MODEL", self.model_var.get())
                # 保存Base URL
                set_key(".env", "DASHSCOPE_BASE_URL", self.base_url_var.get())
                
                messagebox.showinfo("成功", "配置已保存到 .env 文件")
                
                # 重新加载环境变量
                load_dotenv(".env", override=True)
                
            except Exception as e:
                messagebox.showerror("错误", f"保存配置失败: {str(e)}")
                
        def test_api_key():
            """测试API密钥有效性"""
            api_key = self.api_key_var.get().strip()
            if not api_key:
                messagebox.showwarning("警告", "请先输入API密钥")
                return
                
            try:
                from openai import OpenAI
                client = OpenAI(
                    api_key=api_key,
                    base_url=self.base_url_var.get()
                )
                
                # 发送简单的测试请求
                completion = client.chat.completions.create(
                    model=self.model_var.get(),
                    messages=[{"role": "user", "content": "你好"}],
                    max_tokens=5
                )
                
                if completion.choices[0].message.content:
                    messagebox.showinfo("成功", "API密钥有效！")
                else:
                    messagebox.showwarning("警告", "API响应异常")
                    
            except Exception as e:
                error_msg = str(e)
                if "Authentication" in error_msg:
                    messagebox.showerror("错误", "API密钥无效或已过期")
                elif "rate limit" in error_msg.lower():
                    messagebox.showerror("错误", "请求频率过高")
                else:
                    messagebox.showerror("错误", f"API测试失败: {error_msg}")
        
        ttk.Button(button_frame, text="测试API", command=test_api_key).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="保存配置", command=save_config).pack(side=tk.LEFT, padx=5)
        
        # 配置说明
        info_frame = ttk.LabelFrame(self.content_frame, text="使用说明")
        info_frame.pack(fill=tk.X, padx=20, pady=10)
        
        info_text = """• API密钥可在阿里云DashScope控制台获取
• 保存配置后会自动生效，无需重启应用
• 测试API功能会消耗少量token
• 配置文件存储在项目根目录的.env文件中"""
        
        info_label = ttk.Label(info_frame, text=info_text, justify=tk.LEFT)
        info_label.pack(padx=10, pady=10)
        
        # 设置列权重使输入框可以扩展
        form_frame.columnconfigure(1, weight=1)
        
    def clear_content(self):
        """清空右侧内容区域"""
        for widget in self.content_frame.winfo_children():
            widget.destroy()
            
    def show_home_page(self):
        """显示主页"""
        self.clear_content()
        self.current_page = "home"
        
        # 主页标题
        title_label = ttk.Label(
            self.content_frame, 
            text="欢迎使用 SSL证书获取与管理系统", 
            font=("微软雅黑", 16, "bold")
        )
        title_label.pack(pady=30)
        
        # 功能介绍
        intro_text = """
本系统提供以下功能：

• 学校管理：维护和管理学校基本信息及网站URL
• 政企管理：管理政府机构和企业单位信息
• SSL证书监控：批量获取和分析网站SSL证书信息
• 证书详情查看：详细展示SSL证书的各项属性

使用说明：
1. 点击左侧菜单选择相应功能
2. 在学校/政企管理中添加目标网站
3. 在SSL证书详情页面进行证书获取和分析

注意：确保网络连接正常，部分网站可能需要较长时间响应。
        """
        
        intro_label = ttk.Label(
            self.content_frame,
            text=intro_text,
            font=("微软雅黑", 10),
            justify=tk.LEFT
        )
        intro_label.pack(padx=50, pady=10, anchor=tk.W)
        
        # 快捷操作按钮
        quick_frame = ttk.LabelFrame(self.content_frame, text="快捷操作")
        quick_frame.pack(pady=20, padx=50, fill=tk.X)
        
        ttk.Button(
            quick_frame, 
            text="开始学校管理", 
            command=self.show_school_management,
            width=15
        ).pack(side=tk.LEFT, padx=10, pady=10)
        
        ttk.Button(
            quick_frame, 
            text="政企管理", 
            command=self.show_enterprise_management,
            width=15
        ).pack(side=tk.LEFT, padx=10, pady=10)
        
        ttk.Button(
            quick_frame, 
            text="SSL证书监控", 
            command=self.show_ssl_management,
            width=15
        ).pack(side=tk.LEFT, padx=10, pady=10)
        
    def show_school_management(self):
        """显示学校管理页面"""
        self.clear_content()
        self.current_page = "school_management"
        
        # 创建学校管理界面容器
        school_frame = ttk.Frame(self.content_frame)
        school_frame.pack(fill=tk.BOTH, expand=True)
        
        # 实例化学校管理器（作为嵌入组件）
        from school_manager import SchoolManager
        self.school_manager = SchoolManager(school_frame, is_standalone=False)
        
    def show_enterprise_management(self):
        """显示政企管理页面"""
        self.clear_content()
        self.current_page = "enterprise_management"
        
        # 创建政企管理界面容器
        enterprise_frame = ttk.Frame(self.content_frame)
        enterprise_frame.pack(fill=tk.BOTH, expand=True)
        
        # 实例化政企管理器（作为嵌入组件）
        from enterprise_manager import EnterpriseManager
        self.enterprise_manager = EnterpriseManager(enterprise_frame, is_standalone=False)
        
    def show_partner_management(self):
        """显示合作单位管理页面"""
        self.clear_content()
        self.current_page = "partner_management"
        
        # 创建合作单位管理界面容器
        partner_frame = ttk.Frame(self.content_frame)
        partner_frame.pack(fill=tk.BOTH, expand=True)
        
        # 实例化合作单位管理器（作为嵌入组件）
        from partner_manager import PartnerManager
        self.partner_manager = PartnerManager(partner_frame, is_standalone=False)
        
    def show_ssl_details(self):
        """显示SSL证书详情页面"""
        self.clear_content()
        self.current_page = "ssl_details"
        
        # 标题
        title_label = ttk.Label(
            self.content_frame, 
            text="SSL证书详情", 
            font=("微软雅黑", 14, "bold")
        )
        title_label.pack(pady=10)
        
        # 控制区域
        control_frame = ttk.Frame(self.content_frame)
        control_frame.pack(fill=tk.X, padx=20, pady=5)
        
        # URL输入
        ttk.Label(control_frame, text="目标URL:").pack(side=tk.LEFT, padx=5)
        self.url_var = tk.StringVar()
        url_entry = ttk.Entry(control_frame, textvariable=self.url_var, width=50)
        url_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        # 操作按钮
        button_frame = ttk.Frame(control_frame)
        button_frame.pack(side=tk.RIGHT, padx=5)
        ttk.Button(button_frame, text="获取SSL证书", command=self.get_ssl_cert).pack(side=tk.LEFT, padx=2)
        ttk.Button(button_frame, text="批量获取", command=self.batch_get_ssl).pack(side=tk.LEFT, padx=2)
        ttk.Button(button_frame, text="清空", command=self.clear_ssl_info).pack(side=tk.LEFT, padx=2)
        
        # SSL证书信息显示区域
        info_frame = ttk.LabelFrame(self.content_frame, text="SSL证书信息")
        info_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # 使用ScrolledText显示证书详细信息
        self.ssl_info_text = scrolledtext.ScrolledText(info_frame, wrap=tk.WORD, font=("Consolas", 10))
        self.ssl_info_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 状态栏已经在__init__中创建，不需要重复创建
        # self.status_var = tk.StringVar(value="就绪")
        # status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        # # 如果状态栏不存在，则创建
        # if not hasattr(self, 'status_bar_created'):
        #     status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        #     self.status_bar_created = True
        
    def get_ssl_cert(self):
        """获取单个SSL证书"""
        url = self.url_var.get().strip()
        if not url:
            messagebox.showwarning("警告", "请输入目标URL")
            return
            
        # 验证URL格式
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
            
        self.status_var.set(f"正在获取 {url} 的SSL证书...")
        self.root.update()
        
        try:
            # 在后台线程中执行网络请求，避免UI冻结
            threading.Thread(target=self._get_ssl_cert_thread, args=(url,), daemon=True).start()
        except Exception as e:
            self.status_var.set(f"错误: {str(e)}")
            
    def _get_ssl_cert_thread(self, url):
        """在后台线程中获取SSL证书"""
        try:
            parsed_url = urlparse(url)
            hostname = parsed_url.hostname
            port = parsed_url.port or 443
            
            # 获取SSL证书
            context = ssl.create_default_context()
            with socket.create_connection((hostname, port), timeout=10) as sock:
                with context.wrap_socket(sock, server_hostname=hostname) as ssock:
                    cert = ssock.getpeercert()
                    
            # 格式化证书信息
            cert_info = self.format_certificate_info(cert, url)
            
            # 在主线程中更新UI
            self.root.after(0, self.display_ssl_info, cert_info)
            self.root.after(0, self.status_var.set, f"成功获取 {url} 的SSL证书")
            
        except Exception as e:
            error_msg = f"获取SSL证书失败: {str(e)}"
            self.root.after(0, self.status_var.set, error_msg)
            self.root.after(0, self.display_ssl_info, error_msg)
            
    def format_certificate_info(self, cert, url):
        """格式化证书信息"""
        info_lines = []
        info_lines.append(f"目标URL: {url}")
        info_lines.append("=" * 60)
        
        # 主题信息
        if 'subject' in cert:
            info_lines.append("主题 (Subject):")
            for item in cert['subject']:
                for key, value in item:
                    info_lines.append(f"  {key}: {value}")
        
        # 颁发者信息
        if 'issuer' in cert:
            info_lines.append("\n颁发者 (Issuer):")
            for item in cert['issuer']:
                for key, value in item:
                    info_lines.append(f"  {key}: {value}")
        
        # 有效期
        if 'notBefore' in cert and 'notAfter' in cert:
            info_lines.append(f"\n有效期:")
            info_lines.append(f"  开始: {cert['notBefore']}")
            info_lines.append(f"  结束: {cert['notAfter']}")
            
            # 计算剩余天数
            try:
                end_date = datetime.strptime(cert['notAfter'], '%b %d %H:%M:%S %Y %Z')
                now = datetime.now()
                remaining_days = (end_date - now).days
                info_lines.append(f"  剩余天数: {remaining_days} 天")
            except:
                pass
        
        # 版本和序列号
        info_lines.append(f"\n版本: {cert.get('version', 'N/A')}")
        info_lines.append(f"序列号: {cert.get('serialNumber', 'N/A')}")
        
        # SAN (Subject Alternative Names)
        if 'subjectAltName' in cert:
            info_lines.append("\n主题备用名称 (SAN):")
            for san_type, san_value in cert['subjectAltName']:
                info_lines.append(f"  {san_type}: {san_value}")
                
        return "\n".join(info_lines)
        
    def display_ssl_info(self, info):
        """显示SSL证书信息"""
        if hasattr(self, 'ssl_info_text'):
            self.ssl_info_text.delete(1.0, tk.END)
            self.ssl_info_text.insert(tk.END, info)
        
    def clear_ssl_info(self):
        """清空SSL证书信息"""
        if hasattr(self, 'ssl_info_text'):
            self.ssl_info_text.delete(1.0, tk.END)
        self.url_var.set("")
        self.status_var.set("已清空")
        
    def batch_get_ssl(self):
        """批量获取SSL证书"""
        # 这里可以集成学校管理或政企管理中的数据
        messagebox.showinfo("提示", "批量获取功能将在后续版本中完善，当前支持单个URL获取。")
        
    def show_ssl_management(self):
        """显示SSL管理页面"""
        self.clear_content()
        self.current_page = "ssl_management"
        
        # 标题
        title_label = ttk.Label(
            self.content_frame, 
            text="SSL证书管理", 
            font=("微软雅黑", 14, "bold")
        )
        title_label.pack(pady=10)
        
        # 控制按钮区域
        control_frame = ttk.Frame(self.content_frame)
        control_frame.pack(fill=tk.X, padx=20, pady=5)
        
        ttk.Button(control_frame, text="刷新SSL信息", command=self.refresh_ssl_info).pack(side=tk.LEFT, padx=5)
        ttk.Button(control_frame, text="自动刷新", command=self.toggle_auto_refresh).pack(side=tk.LEFT, padx=5)
        ttk.Button(control_frame, text="导出报告", command=self.export_ssl_report).pack(side=tk.LEFT, padx=5)
        
        # SSL证书信息表格
        table_frame = ttk.LabelFrame(self.content_frame, text="SSL证书监控列表")
        table_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # 创建加载动画框架（初始隐藏）
        self.loading_frame = ttk.Frame(table_frame)
        self.loading_label = ttk.Label(self.loading_frame, text="正在加载SSL证书信息...")
        self.loading_label.pack(pady=20)
        self.loading_dots = ttk.Label(self.loading_frame, text="")
        self.loading_dots.pack()
        
        # 创建表格
        scroll_y = ttk.Scrollbar(table_frame, orient=tk.VERTICAL)
        scroll_x = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL)
        
        self.ssl_tree = ttk.Treeview(
            table_frame, 
            columns=("name", "phone", "issuer", "start_date", "end_date", "remaining_days", "status"),
            show="headings",
            yscrollcommand=scroll_y.set,
            xscrollcommand=scroll_x.set
        )
        scroll_y.config(command=self.ssl_tree.yview)
        scroll_x.config(command=self.ssl_tree.xview)
        
        # 设置列标题
        self.ssl_tree.heading("name", text="单位名称", command=lambda: self.sort_ssl_column("name", False))
        self.ssl_tree.heading("phone", text="联系电话", command=lambda: self.sort_ssl_column("phone", False))
        self.ssl_tree.heading("issuer", text="SSL颁发机构", command=lambda: self.sort_ssl_column("issuer", False))
        self.ssl_tree.heading("start_date", text="颁发日期", command=lambda: self.sort_ssl_column("start_date", False))
        self.ssl_tree.heading("end_date", text="到期日期", command=lambda: self.sort_ssl_column("end_date", False))
        self.ssl_tree.heading("remaining_days", text="剩余天数", command=lambda: self.sort_ssl_column("remaining_days", False))
        self.ssl_tree.heading("status", text="状态", command=lambda: self.sort_ssl_column("status", False))
        
        # 设置列宽
        self.ssl_tree.column("name", width=200)
        self.ssl_tree.column("phone", width=120)
        self.ssl_tree.column("issuer", width=250)
        self.ssl_tree.column("start_date", width=120)
        self.ssl_tree.column("end_date", width=120)
        self.ssl_tree.column("remaining_days", width=80)
        self.ssl_tree.column("status", width=80)
        
        self.ssl_tree.pack(fill=tk.BOTH, expand=True)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        
        # 绑定双击事件打开官网
        self.ssl_tree.bind("<Double-1>", self.open_website_from_ssl_table)
        
        # 初始化SSL数据
        self.ssl_data = []
        self.auto_refresh_enabled = False
        self.refresh_ssl_info()
        
    def open_website_from_ssl_table(self, event):
        """双击SSL表格行打开官网"""
        # 获取选中的行
        selection = self.ssl_tree.selection()
        if not selection:
            return
            
        item_id = selection[0]
        # 获取该行对应的单位名称
        name = self.ssl_tree.item(item_id, "values")[0]
        
        # 在ssl_data中查找对应的URL
        url = None
        for record in self.ssl_data:
            if record["name"] == name:
                url = record["url"]
                break
                
        if url:
            import webbrowser
            try:
                webbrowser.open(url)
            except Exception as e:
                messagebox.showerror("错误", f"无法打开网址: {str(e)}")
        else:
            messagebox.showinfo("提示", "该单位没有配置官网URL")
            
    def get_all_targets(self):
        """获取所有需要监控SSL证书的目标（学校+政企+合作单位），去重处理"""
        targets = []
        seen_names = set()  # 用于去重
        
        # 优先读取合作单位数据（合作单位是我们专门维护的）
        try:
            if os.path.exists("partners.json"):
                with open("partners.json", 'r', encoding='utf-8') as f:
                    partners_data = json.load(f)
                for partner in partners_data:
                    if partner.get("status") == 1 and partner.get("website"):  # 启用且有网站
                        name = partner.get("name")
                        if name not in seen_names:
                            seen_names.add(name)
                            targets.append({
                                "name": name,
                                "url": partner.get("website"),
                                "phone": partner.get("phone", ""),
                                "type": "partner"
                            })
        except Exception as e:
            print(f"读取合作单位数据失败: {e}")
            
        # 读取学校数据（跳过已经在合作单位中的）
        try:
            if os.path.exists("schools.json"):
                with open("schools.json", 'r', encoding='utf-8') as f:
                    schools_data = json.load(f)
                for category in schools_data:
                    for school in category.get("school", []):
                        if school.get("status") == 1 and school.get("website"):  # 启用且有网站
                            name = school.get("name")
                            if name not in seen_names:
                                seen_names.add(name)
                                targets.append({
                                    "name": name,
                                    "url": school.get("website"),
                                    "phone": school.get("phone", ""),
                                    "type": "school"
                                })
        except Exception as e:
            print(f"读取学校数据失败: {e}")
            
        # 读取政企数据（跳过已经在合作单位或学校中的）
        try:
            if os.path.exists("enterprises.json"):
                with open("enterprises.json", 'r', encoding='utf-8') as f:
                    enterprises_data = json.load(f)
                for category in enterprises_data:
                    for enterprise in category.get("enterprises", []):
                        if enterprise.get("status") == 1 and enterprise.get("website"):  # 启用且有网站
                            name = enterprise.get("name")
                            if name not in seen_names:
                                seen_names.add(name)
                                targets.append({
                                    "name": name,
                                    "url": enterprise.get("website"),
                                    "phone": enterprise.get("phone", ""),
                                    "type": "enterprise"
                                })
        except Exception as e:
            print(f"读取政企数据失败: {e}")
            
        return targets
        
    def get_ssl_cert_simple(self, url):
        """简化版SSL证书获取，只返回关键信息"""
        try:
            if not url.startswith(('http://', 'https://')):
                url = 'https://' + url
                
            parsed_url = urlparse(url)
            hostname = parsed_url.hostname
            port = parsed_url.port or 443
            
            context = ssl.create_default_context()
            with socket.create_connection((hostname, port), timeout=10) as sock:
                with context.wrap_socket(sock, server_hostname=hostname) as ssock:
                    cert = ssock.getpeercert()
                    
            # 提取关键信息
            issuer = ""
            if 'issuer' in cert:
                for item in cert['issuer']:
                    for key, value in item:
                        if key == 'organizationName':
                            issuer = value
                            break
                    if issuer:
                        break
            
            start_date = cert.get('notBefore', '')
            end_date = cert.get('notAfter', '')
            
            # 计算剩余天数
            remaining_days = 0
            if end_date:
                try:
                    end_datetime = datetime.strptime(end_date, '%b %d %H:%M:%S %Y %Z')
                    now = datetime.now()
                    remaining_days = (end_datetime - now).days
                except:
                    pass
                    
            return {
                "issuer": issuer,
                "start_date": start_date,
                "end_date": end_date,
                "remaining_days": remaining_days,
                "success": True
            }
        except Exception as e:
            return {
                "issuer": f"错误: {str(e)}",
                "start_date": "",
                "end_date": "",
                "remaining_days": 0,
                "success": False
            }
            
    def refresh_ssl_info(self):
        """刷新SSL证书信息"""
        # 显示加载动画
        self.show_loading_animation()
        
        # 在后台线程中执行SSL获取，避免阻塞UI
        def background_refresh():
            try:
                # 获取所有目标
                targets = self.get_all_targets()
                
                # 并发获取SSL信息（限制并发数避免被封）
                import concurrent.futures
                results = []
                with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
                    future_to_target = {
                        executor.submit(self.get_ssl_cert_simple, target["url"]): target 
                        for target in targets
                    }
                    
                    for future in concurrent.futures.as_completed(future_to_target):
                        target = future_to_target[future]
                        try:
                            ssl_info = future.result()
                            ssl_record = {
                                "name": target["name"],
                                "phone": target["phone"],
                                "url": target["url"],
                                "type": target["type"],  # 保存类型信息
                                "issuer": ssl_info["issuer"],
                                "start_date": ssl_info["start_date"],
                                "end_date": ssl_info["end_date"],
                                "remaining_days": ssl_info["remaining_days"],
                                "success": ssl_info["success"]
                            }
                            results.append((target, ssl_info, ssl_record))
                        except Exception as e:
                            print(f"处理 {target['name']} 时出错: {e}")
                            
                # 按名称排序以保持一致性
                results.sort(key=lambda x: x[0]["name"])
                
                # 在主线程中更新UI
                self.root.after(0, lambda: self.update_ssl_table(results, targets))
                
            except Exception as e:
                print(f"刷新SSL信息时出错: {e}")
                self.root.after(0, lambda: self.hide_loading_animation())
        
        threading.Thread(target=background_refresh, daemon=True).start()
        
    def show_loading_animation(self):
        """显示加载动画"""
        # 隐藏表格，显示加载动画
        children = self.ssl_tree.master.winfo_children()
        for child in children:
            if child != self.loading_frame and hasattr(child, 'pack_forget'):
                child.pack_forget()
        
        self.loading_frame.pack(fill=tk.BOTH, expand=True)
        self.animate_loading_dots()
        
    def hide_loading_animation(self):
        """隐藏加载动画，显示表格"""
        self.loading_frame.pack_forget()
        self.ssl_tree.pack(fill=tk.BOTH, expand=True)
        scrollbar_y = self.ssl_tree.master.winfo_children()[1]  # 假设是第二个子元素
        scrollbar_x = self.ssl_tree.master.winfo_children()[2]  # 假设是第三个子元素
        if hasattr(scrollbar_y, 'pack'):
            scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        if hasattr(scrollbar_x, 'pack'):
            scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)
            
    def animate_loading_dots(self):
        """动画效果：加载点"""
        dots = getattr(self, '_dots_count', 0)
        dot_text = "." * (dots % 4)
        self.loading_dots.config(text=dot_text)
        self._dots_count = dots + 1
        
        # 继续动画（如果加载动画仍然显示）
        if self.loading_frame.winfo_viewable():
            self.root.after(500, self.animate_loading_dots)
        
    def update_ssl_table(self, results, targets):
        """更新SSL表格数据"""
        try:
            # 清空表格
            for row in self.ssl_tree.get_children():
                self.ssl_tree.delete(row)
                
            self.ssl_data = []
            
            # 插入数据并设置样式
            for target, ssl_info, ssl_record in results:
                self.ssl_data.append(ssl_record)
                
                status = "正常" if ssl_info["success"] else "异常"
                if ssl_info["success"] and ssl_info["remaining_days"] < 30:
                    status = "即将过期"
                elif ssl_info["success"] and ssl_info["remaining_days"] < 0:
                    status = "已过期"
                    
                item_id = self.ssl_tree.insert("", tk.END, values=(
                    target["name"],
                    target["phone"],
                    ssl_info["issuer"],
                    ssl_info["start_date"],
                    ssl_info["end_date"],
                    ssl_info["remaining_days"],
                    status
                ))
                
                # 设置行样式
                tags = []
                # 为合作单位设置绿色背景
                if target["type"] == "partner":
                    tags.append("partner")
                # 为剩余天数≤60的行设置黄色背景
                if (ssl_info["success"] and 
                    isinstance(ssl_info["remaining_days"], int) and 
                    ssl_info["remaining_days"] <= 60):
                    tags.append("warning")
                    
                if tags:
                    self.ssl_tree.item(item_id, tags=tuple(tags))
                    
            # 配置标签样式
            self.ssl_tree.tag_configure("partner", background="#90EE90")  # 浅绿色背景
            self.ssl_tree.tag_configure("warning", background="#FFFF00")   # 黄色背景
            
            self.status_var.set(f"SSL证书信息更新完成！共监控 {len(targets)} 个目标")
            
        except Exception as e:
            print(f"更新SSL表格时出错: {e}")
            self.status_var.set("SSL证书信息更新失败")
        finally:
            self.hide_loading_animation()
        
    def sort_ssl_column(self, col, reverse):
        """对SSL表格列进行排序"""
        # 获取所有行的数据
        data = [(self.ssl_tree.set(child, col), child) for child in self.ssl_tree.get_children('')]
        
        # 特殊处理剩余天数列（数值排序）
        if col == "remaining_days":
            try:
                data.sort(key=lambda x: int(x[0]) if x[0].lstrip('-').isdigit() else float('inf'), reverse=reverse)
            except:
                data.sort(key=lambda x: x[0], reverse=reverse)
        else:
            # 其他列按字符串排序
            data.sort(key=lambda x: x[0], reverse=reverse)
        
        # 重新排列行
        for index, (val, child) in enumerate(data):
            self.ssl_tree.move(child, '', index)
        
        # 切换排序方向
        self.ssl_tree.heading(col, command=lambda: self.sort_ssl_column(col, not reverse))
        
    def toggle_auto_refresh(self):
        """切换自动刷新"""
        if self.auto_refresh_enabled:
            self.auto_refresh_enabled = False
            self.status_var.set("自动刷新已停止")
        else:
            self.auto_refresh_enabled = True
            self.status_var.set("自动刷新已启动（每5分钟）")
            # 这里可以添加定时器逻辑
            
    def export_ssl_report(self):
        """导出SSL报告为Excel文件"""
        if not self.ssl_data:
            messagebox.showinfo("提示", "没有SSL数据可导出")
            return
            
        try:
            from openpyxl import Workbook
            from openpyxl.styles import PatternFill, Font, Alignment
            from openpyxl.utils import get_column_letter
            
            # 创建工作簿和工作表
            wb = Workbook()
            ws = wb.active
            ws.title = "SSL证书监控报告"
            
            # 设置标题
            title = f"SSL证书监控报告 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            ws.merge_cells('A1:G1')
            ws['A1'] = title
            ws['A1'].font = Font(bold=True, size=14)
            ws['A1'].alignment = Alignment(horizontal='center')
            
            # 表头
            headers = ["单位名称", "联系电话", "SSL颁发机构", "颁发日期", "到期日期", "剩余天数", "状态"]
            ws.append([])
            ws.append(headers)
            
            # 设置表头样式
            header_fill = PatternFill(start_color="D3D3D3", end_color="D3D3D3", fill_type="solid")
            for col in range(1, len(headers) + 1):
                ws.cell(row=2, column=col).fill = header_fill
                ws.cell(row=2, column=col).font = Font(bold=True)
            
            # 黄色背景样式（用于剩余天数≤60）
            yellow_fill = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")
            
            # 添加数据
            for record in self.ssl_data:
                row_data = [
                    record['name'],
                    record['phone'],
                    record['issuer'],
                    record['start_date'],
                    record['end_date'],
                    record['remaining_days'],
                    "正常" if record['success'] else "异常"
                ]
                
                # 处理状态逻辑
                if record['success']:
                    if record['remaining_days'] < 0:
                        row_data[6] = "已过期"
                    elif record['remaining_days'] < 30:
                        row_data[6] = "即将过期"
                
                ws.append(row_data)
                
                # 如果剩余天数≤60，设置黄色背景
                if isinstance(record['remaining_days'], int) and record['remaining_days'] <= 60:
                    current_row = ws.max_row
                    for col in range(1, len(headers) + 1):
                        ws.cell(row=current_row, column=col).fill = yellow_fill
            
            # 调整列宽
            column_widths = [25, 15, 30, 20, 20, 12, 12]
            for i, width in enumerate(column_widths, 1):
                ws.column_dimensions[get_column_letter(i)].width = width
            
            # 保存文件
            report_file = f"ssl_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            wb.save(report_file)

            messagebox.showinfo("成功", f"Excel报告已保存到:\n{report_file}")
            
        except ImportError:
            messagebox.showerror("错误", "缺少openpyxl库，请先安装：pip install openpyxl")
        except Exception as e:
            messagebox.showerror("错误", f"导出Excel失败: {str(e)}")

def main():
    root = tk.Tk()
    app = SSLGetCertApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()