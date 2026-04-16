from playwright.sync_api import sync_playwright
import json
import os


def fetch_school_data(url):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)  # 无头模式，不显示界面
        page = browser.new_page()

        # 注入 console.log 劫持脚本
        page.add_init_script("""
            (function() {
                let originalLog = console.log;
                console.log = function(...args) {
                    let serialized = args.map(arg => {
                        try {
                            return JSON.stringify(arg);
                        } catch (e) {
                            return String(arg);
                        }
                    }).join(' ');
                    originalLog.apply(console, [serialized]);
                };
            })();
        """)

        data_received = []

        def on_console(msg):
            if msg.type == 'log':
                try:
                    # 尝试解析 JSON
                    obj = json.loads(msg.text)
                    data_received.append(obj)
                except:
                    pass

        page.on('console', on_console)
        page.goto(url)
        page.wait_for_timeout(5000)  # 等待数据加载
        browser.close()

        # 通常数据在一个 log 中输出，取第一个非空即可
        for item in data_received:
            if isinstance(item, list) and len(item) > 0:
                return item
        return None


def merge_school_data(new_data, existing_data_file="schools.json"):
    """
    合并新获取的学校数据与现有数据，保留手动添加的字段和手动添加的学校
    """
    # 读取现有数据（如果有）
    existing_data = []
    if os.path.exists(existing_data_file):
        with open(existing_data_file, 'r', encoding='utf-8') as f:
            existing_data = json.load(f)
    
    # 提取所有手动添加的学校
    manual_schools = []
    for category in existing_data:
        for school in category.get("school", []):
            # 检查是否是手动添加的学校
            if school.get("source") == "manual":
                manual_schools.append((category.get("key"), school))
    
    # 创建现有学校的映射（按ID和名称），但排除手动添加的学校
    existing_schools_map = {}
    for category in existing_data:
        for school in category.get("school", []):
            if school.get("source") != "manual":  # 只处理非手动添加的学校
                key = f"{school.get('id', '')}_{school.get('name', '')}"
                existing_schools_map[key] = school
    
    # 合并新数据
    merged_data = []
    processed_schools = set()  # 记录已处理的学校
    
    for new_category in new_data:
        category_key = new_category.get("key")
        category_name = new_category.get("name")
        new_schools = new_category.get("school", [])
        
        merged_category = {
            "key": category_key,
            "name": category_name,
            "school": []
        }
        
        for new_school in new_schools:
            school_id = new_school.get("id")
            school_name = new_school.get("name")
            key = f"{school_id}_{school_name}"
            
            # 如果存在对应的现有学校（非手动添加），合并数据
            if key in existing_schools_map:
                existing_school = existing_schools_map[key]
                # 保留现有学校的自定义字段（如website, phone等）
                merged_school = existing_school.copy()
                # 更新基础信息，但保留手动字段
                for k, v in new_school.items():
                    if k not in ['website', 'address', 'desc', 'phone', 'source']:
                        merged_school[k] = v
                merged_category["school"].append(merged_school)
                processed_schools.add(key)
            else:
                # 新学校，直接添加（自动来源）
                new_school["source"] = "auto"
                merged_category["school"].append(new_school)
        
        merged_data.append(merged_category)
    
    # 添加手动添加的学校到对应类别
    for category_key, manual_school in manual_schools:
        # 找到对应的类别
        target_category = None
        for category in merged_data:
            if category.get("key") == category_key:
                target_category = category
                break
        
        if target_category is None:
            # 如果类别不存在，创建一个新的
            target_category = {
                "key": category_key,
                "name": "本科院校" if category_key == 411 else "高职高专",
                "school": []
            }
            merged_data.append(target_category)
        
        # 添加手动学校
        target_category["school"].append(manual_school)
    
    return merged_data


if __name__ == '__main__':
    url = 'https://gxlz.scbdc.edu.cn/webuser/index.html#/Home'  #高校网络理政平台获取四川省高校数据
    schools = fetch_school_data(url)
    if schools:
        print(f"共获取 {len(schools)} 个院校类别")
        # 合并数据而不是直接覆盖
        merged_schools = merge_school_data(schools)
        with open('schools.json', 'w', encoding='utf-8') as f:
            json.dump(merged_schools, f, ensure_ascii=False, indent=2)
        print("数据已合并保存到 schools.json")