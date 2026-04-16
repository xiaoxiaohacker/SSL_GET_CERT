import json
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
from datetime import datetime
import os
import threading

# 导入OpenAI客户端（用于Qwen）
try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    print("警告: openai库未安装，AI获取官网功能将不可用")

# 导入dotenv支持.env文件
try:
    from dotenv import load_dotenv
    load_dotenv()  # 加载.env文件
    DOTENV_AVAILABLE = True
except ImportError:
    DOTENV_AVAILABLE = False
    print("警告: python-dotenv库未安装，将使用系统环境变量")

DATA_FILE = "enterprises.json"

class EnterpriseManager:
    def __init__(self, parent, is_standalone=True):
        """
        初始化政府/企业管理器
        parent: 父容器（可以是Tk根窗口或Frame）
        is_standalone: 是否作为独立窗口运行（True）还是作为嵌入组件（False）
        """
        self.parent = parent
        self.is_standalone = is_standalone
        
        if is_standalone:
            # 作为独立窗口运行
            self.root = parent
            self.root.title("政府/企业管理工具")
            self.root.geometry("1200x700")
            self.data = self.load_data()
            self.current_category = None  # 当前显示的类别 key (1: 政府机构, 2: 企业单位)
            self.create_widgets()
            self.load_category(1)  # 默认显示政府机构
        else:
            # 作为嵌入组件运行
            self.root = parent  # 这里parent是一个Frame
            self.data = self.load_data()
            self.current_category = None
            self.create_embedded_widgets()
            self.load_category(1)
    
    def load_data(self):
        """加载 JSON 数据"""
        if not os.path.exists(DATA_FILE):
            # 如果文件不存在，创建默认数据结构
            default_data = [
                {
                    "key": 1,
                    "name": "政府机构",
                    "enterprises": []
                },
                {
                    "key": 2,
                    "name": "企业单位", 
                    "enterprises": []
                }
            ]
            with open(DATA_FILE, 'w', encoding='utf-8') as f:
                json.dump(default_data, f, ensure_ascii=False, indent=2)
            return default_data
            
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)

    def save_data(self):
        """保存数据到 JSON 文件"""
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)
        if self.is_standalone:
            messagebox.showinfo("提示", "数据已保存")

    def create_widgets(self):
        """创建独立窗口的界面组件"""
        self._create_common_widgets()
        
    def create_embedded_widgets(self):
        """创建嵌入式界面组件（用于在Frame中显示）"""
        self._create_common_widgets()
        
    def _create_common_widgets(self):
        """创建通用的界面组件"""
        # 顶部：类别切换 + 搜索
        top_frame = ttk.Frame(self.root)
        top_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Label(top_frame, text="机构类别:").pack(side=tk.LEFT, padx=5)
        self.category_var = tk.StringVar(value="政府机构")
        category_combo = ttk.Combobox(top_frame, textvariable=self.category_var,
                                      values=["政府机构", "企业单位"], state="readonly", width=15)
        category_combo.pack(side=tk.LEFT, padx=5)
        category_combo.bind("<<ComboboxSelected>>", self.on_category_change)

        ttk.Label(top_frame, text="搜索:").pack(side=tk.LEFT, padx=5)
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(top_frame, textvariable=self.search_var, width=30)
        search_entry.pack(side=tk.LEFT, padx=5)
        search_entry.bind("<KeyRelease>", self.on_search)

        # 按钮区域
        btn_frame = ttk.Frame(self.root)
        btn_frame.pack(fill=tk.X, padx=10, pady=5)
        ttk.Button(btn_frame, text="添加机构", command=self.add_enterprise).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="编辑机构", command=self.edit_enterprise).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="删除机构", command=self.delete_enterprise).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="刷新", command=self.refresh).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="保存", command=self.save_data).pack(side=tk.LEFT, padx=5)

        # 表格区域
        tree_frame = ttk.Frame(self.root)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        scroll_y = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL)
        scroll_x = ttk.Scrollbar(tree_frame, orient=tk.HORIZONTAL)

        self.tree = ttk.Treeview(tree_frame, columns=("id", "name", "type", "szcx", "szqx", "website", "status"),
                                 show="headings", yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
        scroll_y.config(command=self.tree.yview)
        scroll_x.config(command=self.tree.xview)

        self.tree.heading("id", text="ID")
        self.tree.heading("name", text="机构名称")
        self.tree.heading("type", text="机构类型")
        self.tree.heading("szcx", text="所在城市")
        self.tree.heading("szqx", text="所在区县")
        self.tree.heading("website", text="网站URL")
        self.tree.heading("status", text="状态")

        self.tree.column("id", width=50)
        self.tree.column("name", width=200)
        self.tree.column("type", width=120)
        self.tree.column("szcx", width=100)
        self.tree.column("szqx", width=100)
        self.tree.column("website", width=200)
        self.tree.column("status", width=60)

        self.tree.pack(fill=tk.BOTH, expand=True)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_x.pack(side=tk.BOTTOM, fill=tk.X)

        # 绑定双击编辑
        self.tree.bind("<Double-1>", lambda e: self.edit_enterprise())

    def on_category_change(self, event=None):
        """切换类别"""
        cat_name = self.category_var.get()
        if cat_name == "政府机构":
            self.load_category(1)
        else:
            self.load_category(2)

    def load_category(self, key):
        """加载某个类别的机构数据"""
        self.current_category = key
        self.refresh()

    def get_current_enterprises(self):
        """获取当前类别的机构列表"""
        for cat in self.data:
            if cat.get("key") == self.current_category:
                return cat.get("enterprises", [])
        return []

    def refresh(self):
        """刷新表格显示，应用搜索过滤"""
        if self.current_category is None:
            return
        enterprises = self.get_current_enterprises()
        search_text = self.search_var.get().strip().lower()

        # 清空表格
        for row in self.tree.get_children():
            self.tree.delete(row)

        # 过滤并插入
        for enterprise in enterprises:
            if search_text:
                if (search_text in enterprise.get("name", "").lower() or
                    search_text in enterprise.get("type", "").lower() or
                    search_text in enterprise.get("szcx", "").lower() or
                    search_text in enterprise.get("website", "").lower()):
                    self.insert_enterprise_row(enterprise)
            else:
                self.insert_enterprise_row(enterprise)

    def insert_enterprise_row(self, enterprise):
        """向表格插入一行"""
        self.tree.insert("", tk.END, values=(
            enterprise.get("id", ""),
            enterprise.get("name", ""),
            enterprise.get("type", ""),
            enterprise.get("szcx", ""),
            enterprise.get("szqx", ""),
            enterprise.get("website", ""),
            "启用" if enterprise.get("status") == 1 else "停用"
        ))

    def on_search(self, event=None):
        """搜索响应"""
        self.refresh()

    def get_selected_enterprise(self):
        """获取当前选中的机构对象"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("提示", "请先选择一条记录")
            return None
        enterprise_id = int(self.tree.item(selected[0])["values"][0])
        enterprises = self.get_current_enterprises()
        for e in enterprises:
            if e["id"] == enterprise_id:
                return e
        return None

    def add_enterprise(self):
        """添加机构"""
        if self.current_category is None:
            return
        # 获取当前类别下的最大 ID
        enterprises = self.get_current_enterprises()
        max_id = max([e["id"] for e in enterprises]) if enterprises else 0
        new_id = max_id + 1

        # 弹出编辑窗口
        self.edit_window(None, new_id)

    def edit_enterprise(self):
        """编辑机构"""
        enterprise = self.get_selected_enterprise()
        if enterprise:
            self.edit_window(enterprise)

    def delete_enterprise(self):
        """删除机构"""
        enterprise = self.get_selected_enterprise()
        if not enterprise:
            return
        if messagebox.askyesno("确认删除", f"确定要删除机构“{enterprise['name']}”吗？"):
            enterprises = self.get_current_enterprises()
            enterprises.remove(enterprise)
            self.save_data()
            self.refresh()

    def edit_window(self, enterprise=None, new_id=None):
        """弹出编辑窗口，enterprise 为 None 时表示新增"""
        win = tk.Toplevel(self.root)
        win.title("编辑机构信息" if enterprise else "添加机构")
        win.geometry("500x550")
        win.resizable(False, False)

        # 表单字段
        fields = {}
        labels = [
            ("机构名称", "name"),
            ("机构类型", "type"),
            ("所在城市", "szcx"),
            ("所在区县", "szqx"),
            ("网站URL", "website"),
            ("联系电话", "phone"),
            ("详细地址", "address"),
            ("描述", "desc"),
        ]
        row = 0
        for label, key in labels:
            ttk.Label(win, text=label+":").grid(row=row, column=0, sticky=tk.W, padx=10, pady=5)
            if key == "desc":
                entry = scrolledtext.ScrolledText(win, width=40, height=5)
            else:
                entry = ttk.Entry(win, width=40)
            entry.grid(row=row, column=1, padx=10, pady=5)
            fields[key] = entry
            row += 1

        # 状态
        ttk.Label(win, text="状态:").grid(row=row, column=0, sticky=tk.W, padx=10, pady=5)
        status_var = tk.IntVar(value=1)
        ttk.Radiobutton(win, text="启用", variable=status_var, value=1).grid(row=row, column=1, sticky=tk.W)
        row += 1
        ttk.Radiobutton(win, text="停用", variable=status_var, value=0).grid(row=row, column=1, sticky=tk.W)
        row += 1

        # 如果是编辑，填充现有数据
        if enterprise:
            for key, entry in fields.items():
                if key == "desc":
                    entry.insert(tk.END, enterprise.get(key, ""))
                else:
                    entry.insert(0, enterprise.get(key, ""))
            status_var.set(enterprise.get("status", 1))

        # 添加状态标签
        status_label = ttk.Label(win, text="", foreground="green")
        status_label.grid(row=row, column=0, columnspan=2, pady=5)
        row += 1

        # 添加AI获取按钮（如果有openai库）
        if OPENAI_AVAILABLE:
            def ai_get_website():
                """使用AI获取官网URL并显示状态"""
                name = fields["name"].get().strip()
                if not name:
                    status_label.config(text="请先输入机构名称", foreground="red")
                    return
                    
                # 检查是否安装了openai库
                if not OPENAI_AVAILABLE:
                    status_label.config(text="缺少openai库，请先安装", foreground="red")
                    return
                    
                # 获取API密钥（优先从.env，其次系统环境变量）
                api_key = os.getenv("DASHSCOPE_API_KEY")
                if not api_key:
                    status_label.config(text="请配置DASHSCOPE_API_KEY", foreground="red")
                    return
                    
                # 获取配置参数
                model = os.getenv("QWEN_MODEL", "qwen3.6-plus")
                base_url = os.getenv("DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
                    
                # 保存引用，用于后台线程回调
                current_website_entry = fields["website"]
                current_status_label = status_label
                    
                def ai_request():
                    try:
                        current_status_label.config(text="正在获取官网URL...", foreground="blue")
                        client = OpenAI(
                            api_key=api_key,
                            base_url=base_url,
                        )
                        
                        prompt = f"""你是一个专业的网站信息查询助手。请为以下机构提供最可能的官方网站URL。
机构名称：{name}
请只返回一个最可能的官网URL，格式为完整的https://开头的URL，不要包含任何其他文字或说明。
如果不确定，请返回空字符串。"""
                        
                        completion = client.chat.completions.create(
                            model=model,
                            messages=[{'role': 'user', 'content': prompt}],
                            temperature=0.3,
                            max_tokens=100
                        )
                        
                        result = completion.choices[0].message.content.strip()
                        
                        # 验证返回结果是否为有效URL
                        if result and (result.startswith("http://") or result.startswith("https://")):
                            def update_success():
                                current_website_entry.delete(0, tk.END)
                                current_website_entry.insert(0, result)
                                current_status_label.config(text="✅ 官网URL已获取", foreground="green")
                            self.root.after(0, update_success)
                        else:
                            self.root.after(0, lambda: current_status_label.config(text="❌ AI未找到有效URL", foreground="red"))
                            
                    except Exception as e:
                        error_msg = str(e)
                        if "Authentication" in error_msg:
                            error_msg = "API密钥无效"
                        elif "rate limit" in error_msg.lower():
                            error_msg = "请求频率过高"
                        self.root.after(0, lambda: current_status_label.config(text=f"❌ {error_msg}", foreground="red"))
                
                # 在后台线程中执行AI请求，避免阻塞UI
                threading.Thread(target=ai_request, daemon=True).start()
            
            ai_btn = ttk.Button(win, text="AI获取官网", command=ai_get_website)
            ai_btn.grid(row=row, column=1, sticky=tk.W, pady=5)
            row += 1

        def save():
            # 收集数据
            new_enterprise = {}
            for key, entry in fields.items():
                if key == "desc":
                    new_enterprise[key] = entry.get("1.0", tk.END).strip()
                else:
                    new_enterprise[key] = entry.get().strip()
            new_enterprise["status"] = status_var.get()
            new_enterprise["category"] = self.current_category
            new_enterprise["add_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            new_enterprise["update_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            # 验证必填字段
            if not new_enterprise["name"]:
                messagebox.showerror("错误", "机构名称不能为空")
                return

            enterprises = self.get_current_enterprises()
            if enterprise:
                # 编辑：更新原有对象
                for key, value in new_enterprise.items():
                    enterprise[key] = value
            else:
                # 新增：设置 id
                new_enterprise["id"] = new_id
                enterprises.append(new_enterprise)

            self.save_data()
            self.refresh()
            win.destroy()

        ttk.Button(win, text="保存", command=save).grid(row=row, column=0, columnspan=2, pady=20)