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

DATA_FILE = "schools.json"

class SchoolManager:
    def __init__(self, parent, is_standalone=True):
        """
        初始化学校管理器
        parent: 父容器（可以是Tk根窗口或Frame）
        is_standalone: 是否作为独立窗口运行（True）还是作为嵌入组件（False）
        """
        self.parent = parent
        self.is_standalone = is_standalone
        
        if is_standalone:
            # 作为独立窗口运行
            self.root = parent
            self.root.title("四川省高校数据管理工具")
            self.root.geometry("1200x700")
            self.data = self.load_data()
            self.current_category = None  # 当前显示的类别 key (411 或 415)
            self.create_widgets()
            self.load_category(411)  # 默认显示本科院校
        else:
            # 作为嵌入组件运行
            self.root = parent  # 这里parent是一个Frame
            self.data = self.load_data()
            self.current_category = None
            self.create_embedded_widgets()
            self.load_category(411)
    
    def load_data(self):
        """加载 JSON 数据"""
        if not os.path.exists(DATA_FILE):
            if self.is_standalone:
                messagebox.showerror("错误", f"找不到数据文件 {DATA_FILE}")
            return []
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

        ttk.Label(top_frame, text="院校类别:").pack(side=tk.LEFT, padx=5)
        self.category_var = tk.StringVar(value="本科院校")
        category_combo = ttk.Combobox(top_frame, textvariable=self.category_var,
                                      values=["本科院校", "高职高专"], state="readonly", width=15)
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
        ttk.Button(btn_frame, text="添加学校", command=self.add_school).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="编辑学校", command=self.edit_school).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="删除学校", command=self.delete_school).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="刷新", command=self.refresh).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="保存", command=self.save_data).pack(side=tk.LEFT, padx=5)
        # 添加获取最新数据按钮
        ttk.Button(btn_frame, text="获取最新数据", command=self.get_school).pack(side=tk.LEFT, padx=5)
        
        # 添加批量AI获取官网URL按钮（如果有openai库）
        if OPENAI_AVAILABLE:
            ttk.Button(btn_frame, text="批量AI获取官网", command=self.batch_ai_get_websites).pack(side=tk.LEFT, padx=5)

        # 表格区域
        tree_frame = ttk.Frame(self.root)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        scroll_y = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL)
        scroll_x = ttk.Scrollbar(tree_frame, orient=tk.HORIZONTAL)

        self.tree = ttk.Treeview(tree_frame, columns=("id", "name", "zgbm", "szcx", "szqx", "bxcc", "website", "status"),
                                 show="headings", yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
        scroll_y.config(command=self.tree.yview)
        scroll_x.config(command=self.tree.xview)

        self.tree.heading("id", text="ID")
        self.tree.heading("name", text="学校名称")
        self.tree.heading("zgbm", text="主管部门")
        self.tree.heading("szcx", text="所在城市")
        self.tree.heading("szqx", text="所在区县")
        self.tree.heading("bxcc", text="办学层次")
        self.tree.heading("website", text="官网URL")  # 添加官网URL列
        self.tree.heading("status", text="状态")

        self.tree.column("id", width=50)
        self.tree.column("name", width=200)
        self.tree.column("zgbm", width=150)
        self.tree.column("szcx", width=100)
        self.tree.column("szqx", width=100)
        self.tree.column("bxcc", width=80)
        self.tree.column("website", width=200)  # 官网URL列宽度
        self.tree.column("status", width=60)

        self.tree.pack(fill=tk.BOTH, expand=True)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_x.pack(side=tk.BOTTOM, fill=tk.X)

        # 绑定双击编辑
        self.tree.bind("<Double-1>", lambda e: self.edit_school())

    def get_school(self):
        """获取最新的学校数据"""
        try:
            from schoolsGet import fetch_school_data, merge_school_data
            import threading
            
            # 显示进度对话框
            progress_win = tk.Toplevel(self.root)
            progress_win.title("获取数据中")
            progress_win.geometry("300x100")
            progress_win.resizable(False, False)
            progress_win.transient(self.root)
            progress_win.grab_set()
            
            ttk.Label(progress_win, text="正在从网络获取最新学校数据...").pack(pady=20)
            progress_bar = ttk.Progressbar(progress_win, mode='indeterminate')
            progress_bar.pack(fill=tk.X, padx=20, pady=10)
            progress_bar.start()
            
            def fetch_data_thread():
                try:
                    # 目标URL
                    url = 'https://gxlz.scbdc.edu.cn/webuser/index.html#/Home'
                    schools_data = fetch_school_data(url)
                    
                    if schools_data:
                        # 合并新数据与现有数据，保留手动添加的字段
                        merged_data = merge_school_data(schools_data, DATA_FILE)
                        
                        # 保存合并后的数据
                        with open(DATA_FILE, 'w', encoding='utf-8') as f:
                            json.dump(merged_data, f, ensure_ascii=False, indent=2)
                        
                        # 更新界面数据
                        self.data = merged_data
                        self.load_category(411)  # 重新加载本科院校
                        
                        # 在主线程中显示成功消息
                        self.root.after(0, lambda: messagebox.showinfo("成功", f"成功获取并合并 {len(merged_data)} 个院校类别的数据！\n手动添加的信息已保留。"))
                    else:
                        self.root.after(0, lambda: messagebox.showwarning("警告", "未能获取到有效的学校数据"))
                        
                except Exception as e:
                    error_msg = f"获取数据失败: {str(e)}"
                    self.root.after(0, lambda: messagebox.showerror("错误", error_msg))
                finally:
                    # 关闭进度窗口
                    self.root.after(0, progress_win.destroy)
            
            # 在后台线程中执行
            threading.Thread(target=fetch_data_thread, daemon=True).start()
            
        except ImportError as e:
            messagebox.showerror("错误", f"导入模块失败: {str(e)}\n请确保已安装playwright: pip install playwright")
        except Exception as e:
            messagebox.showerror("错误", f"获取学校数据时发生错误: {str(e)}")

    def on_category_change(self, event=None):
        """切换类别"""
        cat_name = self.category_var.get()
        if cat_name == "本科院校":
            self.load_category(411)
        else:
            self.load_category(415)

    def load_category(self, key):
        """加载某个类别的学校数据"""
        self.current_category = key
        self.refresh()

    def get_current_schools(self):
        """获取当前类别的学校列表"""
        for cat in self.data:
            if cat.get("key") == self.current_category:
                return cat.get("school", [])
        return []

    def refresh(self):
        """刷新表格显示，应用搜索过滤"""
        if self.current_category is None:
            return
        schools = self.get_current_schools()
        search_text = self.search_var.get().strip().lower()

        # 清空表格
        for row in self.tree.get_children():
            self.tree.delete(row)

        # 过滤并插入
        for school in schools:
            if search_text:
                if (search_text in school.get("name", "").lower() or
                    search_text in school.get("zgbm", "").lower() or
                    search_text in school.get("szcx", "").lower()):
                    self.insert_school_row(school)
            else:
                self.insert_school_row(school)

    def insert_school_row(self, school):
        """向表格插入一行"""
        self.tree.insert("", tk.END, values=(
            school.get("id", ""),
            school.get("name", ""),
            school.get("zgbm", ""),
            school.get("szcx", ""),
            school.get("szqx", ""),
            school.get("bxcc", ""),
            school.get("website", ""),  # 添加官网URL
            "启用" if school.get("status") == 1 else "停用"
        ))

    def on_search(self, event=None):
        """搜索响应"""
        self.refresh()

    def get_selected_school(self):
        """获取当前选中的学校对象"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("提示", "请先选择一条记录")
            return None
        school_id = int(self.tree.item(selected[0])["values"][0])
        schools = self.get_current_schools()
        for s in schools:
            if s["id"] == school_id:
                return s
        return None

    def add_school(self):
        """添加学校"""
        if self.current_category is None:
            return
        # 获取当前类别下的最大 ID
        schools = self.get_current_schools()
        max_id = max([s["id"] for s in schools]) if schools else 0
        new_id = max_id + 1

        # 弹出编辑窗口
        self.edit_window(None, new_id)

    def edit_school(self):
        """编辑学校"""
        school = self.get_selected_school()
        if school:
            self.edit_window(school)

    def delete_school(self):
        """删除学校"""
        school = self.get_selected_school()
        if not school:
            return
        if messagebox.askyesno("确认删除", f"确定要删除学校“{school['name']}”吗？"):
            schools = self.get_current_schools()
            schools.remove(school)
            self.save_data()
            self.refresh()

    def edit_window(self, school=None, new_id=None):
        """弹出编辑窗口，school 为 None 时表示新增"""
        win = tk.Toplevel(self.root)
        win.title("编辑学校信息" if school else "添加学校")
        win.geometry("600x600")
        win.resizable(False, False)

        # 表单字段
        fields = {}
        labels = [
            ("学校名称", "name"),
            ("主管部门", "zgbm"),
            ("所在城市", "szcx"),
            ("所在区县", "szqx"),
            ("办学层次", "bxcc"),
            ("学校代码", "school_code"),
            ("官网URL", "website"),  # 添加官网URL字段
            ("联系电话", "phone"),   # 添加联系电话字段
            ("详细地址", "address"),   # 原json没有address，可以扩展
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
        if school:
            for key, entry in fields.items():
                if key == "desc":
                    entry.insert(tk.END, school.get(key, ""))
                else:
                    entry.insert(0, school.get(key, ""))
            status_var.set(school.get("status", 1))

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
                    status_label.config(text="请先输入学校名称", foreground="red")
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
                        
                        prompt = f"""你是一个专业的网站信息查询助手。请为以下学校提供最可能的官方网站URL。
学校名称：{name}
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
            new_school = {}
            for key, entry in fields.items():
                if key == "desc":
                    new_school[key] = entry.get("1.0", tk.END).strip()
                else:
                    new_school[key] = entry.get().strip()
            new_school["status"] = status_var.get()
            new_school["edu_type"] = self.current_category
            new_school["add_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            new_school["update_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            new_school["longitude"] = ""
            new_school["latitude"] = ""
            new_school["dsj_code_id"] = ""
            
            # 添加数据来源标记
            if not school:  # 新增学校
                new_school["source"] = "manual"  # 手动添加标记
            else:
                # 编辑现有学校，保留原有的source标记
                if "source" not in new_school:
                    new_school["source"] = school.get("source", "auto")

            # 验证必填字段
            if not new_school["name"]:
                messagebox.showerror("错误", "学校名称不能为空")
                return

            schools = self.get_current_schools()
            if school:
                # 编辑：更新原有对象
                for key, value in new_school.items():
                    school[key] = value
            else:
                # 新增：设置 id
                new_school["id"] = new_id
                schools.append(new_school)

            self.save_data()
            self.refresh()
            win.destroy()

        ttk.Button(win, text="保存", command=save).grid(row=row, column=0, columnspan=2, pady=20)

    def set_website_and_show_success(self, url, website_entry):
        """设置官网URL并显示成功信息"""
        website_entry.delete(0, tk.END)
        website_entry.insert(0, url)
        # 移除弹窗，改为在父窗口状态栏显示提示（如果有）或者简单标记
        # 这里我们可以考虑在编辑窗口中添加一个状态标签
        
    def batch_ai_get_websites(self):
        """批量AI获取官网URL"""
        if not OPENAI_AVAILABLE:
            messagebox.showerror("错误", "缺少openai库，请先安装：pip install openai")
            return
            
        # 获取API密钥
        api_key = os.getenv("DASHSCOPE_API_KEY")
        if not api_key:
            messagebox.showerror("错误", "请在.env文件或系统环境变量中设置 DASHSCOPE_API_KEY")
            return
            
        # 获取所有没有官网URL的启用状态学校
        schools_without_website = []
        total_schools = 0
        enabled_schools = 0
        
        for category in self.data:
            for school in category.get("school", []):
                total_schools += 1
                if school.get("status") == 1:
                    enabled_schools += 1
                    website = school.get("website", "").strip()
                    if not website and school.get("name"):
                        schools_without_website.append((category, school))
        
        print(f"DEBUG: 总学校数: {total_schools}, 启用学校数: {enabled_schools}, 需要处理: {len(schools_without_website)}")
        
        if not schools_without_website:
            messagebox.showinfo("提示", f"没有需要获取官网URL的学校\n总学校: {total_schools}, 启用: {enabled_schools}")
            return
            
        # 确认对话框
        confirm = messagebox.askyesno(
            "批量AI获取官网URL", 
            f"找到 {len(schools_without_website)} 个学校需要获取官网URL。\n"
            f"AI调用会产生费用，是否继续？"
        )
        if not confirm:
            return
            
        # 创建进度窗口
        progress_win = tk.Toplevel(self.root)
        progress_win.title("批量获取官网URL")
        progress_win.geometry("400x200")
        progress_win.transient(self.root)
        progress_win.grab_set()
        
        ttk.Label(progress_win, text="正在批量获取官网URL...").pack(pady=10)
        
        progress_var = tk.StringVar(value=f"0/{len(schools_without_website)}")
        progress_label = ttk.Label(progress_win, textvariable=progress_var)
        progress_label.pack(pady=5)
        
        status_var = tk.StringVar(value="准备中...")
        status_label = ttk.Label(progress_win, textvariable=status_var)
        status_label.pack(pady=5)
        
        cancel_flag = {"cancelled": False}
        ttk.Button(progress_win, text="取消", 
                  command=lambda: cancel_flag.update({"cancelled": True})).pack(pady=10)
        
        def batch_process():
            """后台批量处理函数"""
            success_count = 0
            error_count = 0
            
            try:
                client = OpenAI(
                    api_key=api_key,
                    base_url=os.getenv("DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"),
                )
                
                for i, (category, school) in enumerate(schools_without_website):
                    # 在每次循环开始时检查取消标志
                    if cancel_flag["cancelled"]:
                        print(f"DEBUG: 用户取消操作，停止在第 {i} 个学校")
                        break
                        
                    school_name = school.get("name", "")
                    
                    # 更新进度
                    self.root.after(0, lambda i=i, total=len(schools_without_website): 
                                   progress_var.set(f"{i+1}/{total}"))
                    self.root.after(0, lambda name=school_name: 
                                   status_var.set(f"处理: {name}"))
                    
                    try:
                        prompt = f"""你是一个专业的网站信息查询助手。请为以下学校提供最可能的官方网站URL。
学校名称：{school_name}
请只返回一个最可能的官网URL，格式为完整的https://开头的URL，不要包含任何其他文字或说明。
如果不确定，请返回空字符串。"""
                        
                        # 在API调用前再次检查取消标志
                        if cancel_flag["cancelled"]:
                            print(f"DEBUG: 用户取消操作，跳过 {school_name}")
                            break
                            
                        completion = client.chat.completions.create(
                            model=os.getenv("QWEN_MODEL", "qwen3.6-plus"),
                            messages=[{'role': 'user', 'content': prompt}],
                            temperature=0.3,
                            max_tokens=100,
                            timeout=30
                        )
                        
                        # 在处理结果前再次检查取消标志
                        if cancel_flag["cancelled"]:
                            print(f"DEBUG: 用户取消操作，跳过处理 {school_name} 的结果")
                            break
                            
                        result = completion.choices[0].message.content.strip()
                        
                        if result and (result.startswith("http://") or result.startswith("https://")):
                            school["website"] = result
                            success_count += 1
                            # 调试：确保数据已修改
                            print(f"DEBUG: 设置 {school_name} 的官网为: {result}")
                        else:
                            error_count += 1
                            
                    except Exception as e:
                        error_count += 1
                        print(f"处理 {school_name} 时出错: {e}")
                        
                    # 避免请求过于频繁
                    import time
                    time.sleep(0.5)
                    
                    # 在sleep后再次检查取消标志
                    if cancel_flag["cancelled"]:
                        print(f"DEBUG: 用户取消操作，sleep后停止在第 {i+1} 个学校")
                        break
                    
            except Exception as e:
                self.root.after(0, lambda: status_var.set(f"严重错误: {str(e)}"))
                time.sleep(2)
                
            finally:
                # 完成后更新UI
                def finish_callback():
                    progress_win.destroy()
                    # 验证数据是否真的被修改
                    modified_count = 0
                    for category in self.data:
                        for school in category.get("school", []):
                            if school.get("website"):
                                modified_count += 1
                    
                    print(f"DEBUG: 保存前检测到 {modified_count} 个学校有官网URL")
                    
                    # 强制保存数据到文件
                    try:
                        with open(DATA_FILE, 'w', encoding='utf-8') as f:
                            json.dump(self.data, f, ensure_ascii=False, indent=2)
                        print(f"DEBUG: 数据已保存到 {DATA_FILE}")
                        self.refresh()  # 刷新表格显示
                        if cancel_flag["cancelled"]:
                            messagebox.showinfo("批量获取已取消", 
                                              f"已处理 {success_count + error_count} 个学校\n"
                                              f"成功获取 {success_count} 个官网URL\n"
                                              f"失败 {error_count} 个")
                        else:
                            messagebox.showinfo("批量获取完成", 
                                              f"成功获取 {success_count} 个官网URL\n"
                                              f"失败 {error_count} 个\n"
                                              f"当前有 {modified_count} 个学校包含官网URL")
                    except Exception as e:
                        messagebox.showerror("保存失败", f"数据保存失败: {str(e)}")
                    
                self.root.after(0, finish_callback)
        
        # 在后台线程中执行
        threading.Thread(target=batch_process, daemon=True).start()

if __name__ == "__main__":
    root = tk.Tk()
    app = SchoolManager(root)
    root.mainloop()