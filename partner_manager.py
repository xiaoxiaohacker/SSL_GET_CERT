import json
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, scrolledtext
from datetime import datetime
import os

DATA_FILE = "partners.json"

class PartnerManager:
    def __init__(self, parent, is_standalone=True):
        """
        初始化合作单位管理器
        parent: 父容器（可以是Tk根窗口或Frame）
        is_standalone: 是否作为独立窗口运行（True）还是作为嵌入组件（False）
        """
        self.parent = parent
        self.is_standalone = is_standalone
        
        if is_standalone:
            # 作为独立窗口运行
            self.root = parent
            self.root.title("合作单位管理工具")
            self.root.geometry("1200x700")
            self.data = self.load_data()
            self.create_widgets()
            self.refresh()  # 添加自动刷新
        else:
            # 作为嵌入组件运行
            self.root = parent  # 这里parent是一个Frame
            self.data = self.load_data()
            self.create_embedded_widgets()
            self.refresh()  # 添加自动刷新
    
    def load_data(self):
        """加载 JSON 数据"""
        if not os.path.exists(DATA_FILE):
            # 如果文件不存在，创建默认空数据
            default_data = []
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
        # 顶部：搜索 + 操作按钮
        top_frame = ttk.Frame(self.root)
        top_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Label(top_frame, text="搜索:").pack(side=tk.LEFT, padx=5)
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(top_frame, textvariable=self.search_var, width=30)
        search_entry.pack(side=tk.LEFT, padx=5)
        search_entry.bind("<KeyRelease>", self.on_search)

        # 按钮区域
        btn_frame = ttk.Frame(self.root)
        btn_frame.pack(fill=tk.X, padx=10, pady=5)
        ttk.Button(btn_frame, text="从学校添加", command=self.add_from_schools).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="从政企添加", command=self.add_from_enterprises).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="手动添加", command=self.add_partner_manually).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="编辑合作单位", command=self.edit_partner).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="删除合作单位", command=self.delete_partner).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="刷新", command=self.refresh).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="保存", command=self.save_data).pack(side=tk.LEFT, padx=5)

        # 表格区域
        tree_frame = ttk.Frame(self.root)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        scroll_y = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL)
        scroll_x = ttk.Scrollbar(tree_frame, orient=tk.HORIZONTAL)

        self.tree = ttk.Treeview(tree_frame, columns=("id", "name", "source_type", "source_name", "website", "phone", "status"),
                                 show="headings", yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
        scroll_y.config(command=self.tree.yview)
        scroll_x.config(command=self.tree.xview)

        self.tree.heading("id", text="ID")
        self.tree.heading("name", text="单位名称")
        self.tree.heading("source_type", text="来源类型")
        self.tree.heading("source_name", text="原始来源")
        self.tree.heading("website", text="官网URL")
        self.tree.heading("phone", text="联系电话")
        self.tree.heading("status", text="状态")

        self.tree.column("id", width=50)
        self.tree.column("name", width=200)
        self.tree.column("source_type", width=80)
        self.tree.column("source_name", width=150)
        self.tree.column("website", width=200)
        self.tree.column("phone", width=120)
        self.tree.column("status", width=60)

        self.tree.pack(fill=tk.BOTH, expand=True)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_x.pack(side=tk.BOTTOM, fill=tk.X)

        # 绑定双击编辑
        self.tree.bind("<Double-1>", lambda e: self.edit_partner())

    def refresh(self):
        """刷新表格显示，应用搜索过滤"""
        partners = self.data
        search_text = self.search_var.get().strip().lower()

        # 清空表格
        for row in self.tree.get_children():
            self.tree.delete(row)

        # 过滤并插入
        for partner in partners:
            if search_text:
                if (search_text in partner.get("name", "").lower() or
                    search_text in partner.get("website", "").lower() or
                    search_text in partner.get("phone", "").lower()):
                    self.insert_partner_row(partner)
            else:
                self.insert_partner_row(partner)

    def insert_partner_row(self, partner):
        """向表格插入一行"""
        source_type = partner.get("source_type", "手动")
        source_name = partner.get("source_name", "")
        if source_type == "school":
            source_type_display = "学校"
        elif source_type == "enterprise":
            source_type_display = "政企"
        else:
            source_type_display = "手动"
            
        self.tree.insert("", tk.END, values=(
            partner.get("id", ""),
            partner.get("name", ""),
            source_type_display,
            source_name,
            partner.get("website", ""),
            partner.get("phone", ""),
            "启用" if partner.get("status") == 1 else "停用"
        ))

    def on_search(self, event=None):
        """搜索响应"""
        self.refresh()

    def get_selected_partner(self):
        """获取当前选中的合作单位对象"""
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("提示", "请先选择一条记录")
            return None
        partner_id = int(self.tree.item(selected[0])["values"][0])
        for p in self.data:
            if p["id"] == partner_id:
                return p
        return None

    def add_from_schools(self):
        """从学校数据中选择添加"""
        try:
            if not os.path.exists("schools.json"):
                messagebox.showwarning("警告", "学校数据文件不存在")
                return
                
            with open("schools.json", 'r', encoding='utf-8') as f:
                schools_data = json.load(f)
                
            # 获取所有启用的学校
            schools = []
            for category in schools_data:
                for school in category.get("school", []):
                    if school.get("status") == 1:
                        schools.append(school)
                        
            if not schools:
                messagebox.showinfo("提示", "没有可用的学校数据")
                return
                
            # 弹出选择对话框
            self.show_selection_dialog(schools, "学校", "school")
            
        except Exception as e:
            messagebox.showerror("错误", f"读取学校数据失败: {str(e)}")

    def add_from_enterprises(self):
        """从政企数据中选择添加"""
        try:
            if not os.path.exists("enterprises.json"):
                messagebox.showwarning("警告", "政企数据文件不存在")
                return
                
            with open("enterprises.json", 'r', encoding='utf-8') as f:
                enterprises_data = json.load(f)
                
            # 获取所有启用的政企单位
            enterprises = []
            for category in enterprises_data:
                for enterprise in category.get("enterprises", []):
                    if enterprise.get("status") == 1:
                        enterprises.append(enterprise)
                        
            if not enterprises:
                messagebox.showinfo("提示", "没有可用的政企数据")
                return
                
            # 弹出选择对话框
            self.show_selection_dialog(enterprises, "政企", "enterprise")
            
        except Exception as e:
            messagebox.showerror("错误", f"读取政企数据失败: {str(e)}")

    def show_selection_dialog(self, items, item_type, source_type):
        """显示选择对话框"""
        dialog = tk.Toplevel(self.root)
        dialog.title(f"从{item_type}中选择")
        dialog.geometry("600x400")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # 搜索框
        search_frame = ttk.Frame(dialog)
        search_frame.pack(fill=tk.X, padx=10, pady=5)
        ttk.Label(search_frame, text="搜索:").pack(side=tk.LEFT)
        search_var = tk.StringVar()
        search_entry = ttk.Entry(search_frame, textvariable=search_var, width=30)
        search_entry.pack(side=tk.LEFT, padx=5)
        
        # 列表框
        list_frame = ttk.Frame(dialog)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        listbox = tk.Listbox(list_frame, selectmode=tk.MULTIPLE)
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=listbox.yview)
        listbox.configure(yscrollcommand=scrollbar.set)
        
        # 保存过滤后的项目列表
        filtered_items = []
        
        # 填充数据
        def fill_listbox():
            nonlocal filtered_items
            listbox.delete(0, tk.END)
            filtered_items = []
            search_text = search_var.get().strip().lower()
            
            for item in items:
                if search_text:
                    if (search_text in item.get("name", "").lower() or
                        search_text in item.get("zgbm", "").lower() or
                        search_text in item.get("type", "").lower()):
                        listbox.insert(tk.END, item.get("name"))
                        filtered_items.append(item)
                else:
                    listbox.insert(tk.END, item.get("name"))
                    filtered_items.append(item)
                    
        fill_listbox()
        search_var.trace('w', lambda *args: fill_listbox())
        
        listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 按钮
        button_frame = ttk.Frame(dialog)
        button_frame.pack(fill=tk.X, padx=10, pady=5)
        
        def confirm_selection():
            selected_indices = listbox.curselection()
            if not selected_indices:
                messagebox.showwarning("警告", "请至少选择一个单位")
                return
                
            # 使用过滤后的项目列表，而不是原始列表
            selected_items = [filtered_items[i] for i in selected_indices]
            self.add_selected_partners(selected_items, source_type, item_type)
            dialog.destroy()
            
        ttk.Button(button_frame, text="确定", command=confirm_selection).pack(side=tk.RIGHT, padx=5)
        ttk.Button(button_frame, text="取消", command=dialog.destroy).pack(side=tk.RIGHT, padx=5)

    def add_selected_partners(self, items, source_type, source_name):
        """添加选中的单位到合作单位列表"""
        max_id = max([p["id"] for p in self.data]) if self.data else 0
        
        for item in items:
            # 检查是否已存在
            exists = False
            for partner in self.data:
                if (partner.get("name") == item.get("name") and 
                    partner.get("source_type") == source_type):
                    exists = True
                    break
                    
            if exists:
                continue
                
            max_id += 1
            new_partner = {
                "id": max_id,
                "name": item.get("name"),
                "website": item.get("website", ""),
                "phone": item.get("phone", ""),
                "source_type": source_type,
                "source_name": source_name,
                "status": 1,
                "add_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "update_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            self.data.append(new_partner)
            
        self.save_data()
        self.refresh()
        messagebox.showinfo("成功", f"成功添加 {len(items)} 个合作单位")

    def add_partner_manually(self):
        """手动添加合作单位"""
        max_id = max([p["id"] for p in self.data]) if self.data else 0
        new_id = max_id + 1
        self.edit_window(None, new_id)

    def edit_partner(self):
        """编辑合作单位"""
        partner = self.get_selected_partner()
        if partner:
            self.edit_window(partner)

    def delete_partner(self):
        """删除合作单位"""
        partner = self.get_selected_partner()
        if not partner:
            return
        if messagebox.askyesno("确认删除", f"确定要删除合作单位“{partner['name']}”吗？"):
            self.data.remove(partner)
            self.save_data()
            self.refresh()

    def edit_window(self, partner=None, new_id=None):
        """弹出编辑窗口，partner 为 None 时表示新增"""
        win = tk.Toplevel(self.root)
        win.title("编辑合作单位信息" if partner else "添加合作单位")
        win.geometry("500x500")
        win.resizable(False, False)

        # 表单字段
        fields = {}
        labels = [
            ("单位名称", "name"),
            ("官网URL", "website"),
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
        if partner:
            for key, entry in fields.items():
                if key == "desc":
                    entry.insert(tk.END, partner.get(key, ""))
                else:
                    entry.insert(0, partner.get(key, ""))
            status_var.set(partner.get("status", 1))

        def save():
            # 收集数据
            new_partner = {}
            for key, entry in fields.items():
                if key == "desc":
                    new_partner[key] = entry.get("1.0", tk.END).strip()
                else:
                    new_partner[key] = entry.get().strip()
            new_partner["status"] = status_var.get()
            new_partner["add_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            new_partner["update_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            new_partner["source_type"] = "manual"
            new_partner["source_name"] = "手动添加"

            # 验证必填字段
            if not new_partner["name"]:
                messagebox.showerror("错误", "单位名称不能为空")
                return

            if partner:
                # 编辑：更新原有对象
                for key, value in new_partner.items():
                    partner[key] = value
                partner["update_time"] = new_partner["update_time"]
            else:
                # 新增：设置 id
                new_partner["id"] = new_id
                self.data.append(new_partner)

            self.save_data()
            self.refresh()
            win.destroy()

        ttk.Button(win, text="保存", command=save).grid(row=row, column=0, columnspan=2, pady=20)