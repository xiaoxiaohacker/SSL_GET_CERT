import tkinter as tk
from tkinter import ttk, messagebox
import os
from dotenv import load_dotenv, set_key

class ConfigManager:
    def __init__(self, root):
        self.root = root
        self.env_file = ".env"
        
    def show_config_window(self):
        """显示配置窗口"""
        config_win = tk.Toplevel(self.root)
        config_win.title("API配置管理")
        config_win.geometry("500x300")
        config_win.transient(self.root)
        config_win.grab_set()
        
        # 加载当前配置
        if os.path.exists(self.env_file):
            load_dotenv(self.env_file)
        else:
            # 创建默认.env文件
            with open(self.env_file, 'w', encoding='utf-8') as f:
                f.write("# DashScope API 配置\nDASHSCOPE_API_KEY=\n")
            load_dotenv(self.env_file)
            
        # API密钥输入框
        ttk.Label(config_win, text="DashScope API密钥:").pack(pady=(20, 5))
        
        api_key_var = tk.StringVar(value=os.getenv("DASHSCOPE_API_KEY", ""))
        api_key_entry = ttk.Entry(config_win, textvariable=api_key_var, width=60, show="*")
        api_key_entry.pack(pady=5)
        
        # 显示/隐藏密钥按钮
        def toggle_show_api_key():
            if api_key_entry.cget("show") == "*":
                api_key_entry.config(show="")
                show_btn.config(text="隐藏密钥")
            else:
                api_key_entry.config(show="*")
                show_btn.config(text="显示密钥")
                
        show_btn = ttk.Button(config_win, text="显示密钥", command=toggle_show_api_key)
        show_btn.pack(pady=5)
        
        # 模型选择
        ttk.Label(config_win, text="Qwen模型:").pack(pady=(15, 5))
        model_var = tk.StringVar(value=os.getenv("QWEN_MODEL", "qwen3.6-plus"))
        model_combo = ttk.Combobox(config_win, textvariable=model_var, 
                                  values=["qwen3.6-plus", "qwen-max", "qwen-plus", "qwen-turbo"],
                                  state="readonly", width=57)
        model_combo.pack(pady=5)
        
        # Base URL配置
        ttk.Label(config_win, text="Base URL:").pack(pady=(15, 5))
        base_url_var = tk.StringVar(value=os.getenv("DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"))
        base_url_entry = ttk.Entry(config_win, textvariable=base_url_var, width=60)
        base_url_entry.pack(pady=5)
        
        # 按钮框架
        button_frame = ttk.Frame(config_win)
        button_frame.pack(pady=20)
        
        def save_config():
            """保存配置到.env文件"""
            try:
                # 保存API密钥
                set_key(self.env_file, "DASHSCOPE_API_KEY", api_key_var.get())
                # 保存模型
                set_key(self.env_file, "QWEN_MODEL", model_var.get())
                # 保存Base URL
                set_key(self.env_file, "DASHSCOPE_BASE_URL", base_url_var.get())
                
                messagebox.showinfo("成功", "配置已保存到 .env 文件")
                config_win.destroy()
                
                # 重新加载环境变量
                load_dotenv(self.env_file, override=True)
                
            except Exception as e:
                messagebox.showerror("错误", f"保存配置失败: {str(e)}")
                
        def test_api_key():
            """测试API密钥有效性"""
            api_key = api_key_var.get().strip()
            if not api_key:
                messagebox.showwarning("警告", "请先输入API密钥")
                return
                
            try:
                from openai import OpenAI
                client = OpenAI(
                    api_key=api_key,
                    base_url=base_url_var.get()
                )
                
                # 发送简单的测试请求
                completion = client.chat.completions.create(
                    model=model_var.get(),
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
        ttk.Button(button_frame, text="保存", command=save_config).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="取消", command=config_win.destroy).pack(side=tk.LEFT, padx=5)