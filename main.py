import os
try:
    from config import settings
    if settings.proxy_url:
        os.environ["http_proxy"] = settings.proxy_url
        os.environ["https_proxy"] = settings.proxy_url
        print(f"✅ 已加载代理配置: {settings.proxy_url}")
    else:
        print("ℹ️ 未配置代理，直接连接")
except ImportError:
    pass
import flet as ft
import traceback
from config import settings, logger
if settings.proxy_url:
    os.environ["http_proxy"] = settings.proxy_url
    os.environ["https_proxy"] = settings.proxy_url
    print(f"已加载代理配置: {settings.proxy_url}")
else:
    print("未配置代理，直接连接")

# 导入所有视图
from views.home_view import HomeView
from views.settings_view import SettingsView
from views.storyboard_view import StoryboardView
from views.media_view import MediaView
from views.veo_view import VeoView
from views.nano_view import NanoView
from views.splitter_view import SplitterView
from views.tts_view import TTSView
from views.rewrite_view import RewriteView 
from views.comic_view import ComicView

def main(page: ft.Page):
    page.title = "漫影智造"
    page.window.icon = "logo.ico"
   
    # ==================== 【新增代码开始】 ====================
    # 【修改】设置默认窗口大小 (适配 16寸 屏幕的大屏体验)
    # 16寸屏幕通常逻辑分辨率较高，这里设置为 1600x1000 以获得更佳视野
    try:
        page.window.width = 1600   # 宽度加大
        page.window.height = 1000  # 高度加大
        page.window.min_width = 1000
        page.window.min_height = 650
        # page.window.center()       # 启动时居中
    except Exception as e:
        print(f"新版窗口设置失败 (尝试旧版写法): {e}")
        
    # 兼容旧版 Flet 写法 (双重保险)
    try:
        page.window_width = 1600
        page.window_height = 1000
        page.window_min_width = 1000
        page.window_min_height = 650
    except: pass

    # 核心：必须立即 Update 才能生效
    page.update()
    # ==================== 【新增代码结束】 ====================
    
    page.padding = 0
    
    c = settings.theme
    page.bgcolor = c["bg_app"]
    page.theme_mode = ft.ThemeMode.LIGHT if c["mode"] == "light" else ft.ThemeMode.DARK
    
    content_stack = ft.Stack(expand=True)
    
    transparent_pixel = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="
    bg_image = ft.Image(src_base64=transparent_pixel, src="", fit=ft.ImageFit.COVER, opacity=0, expand=True)
    bg_gradient = ft.Container(expand=True, gradient=None)
    bg_overlay = ft.Container(expand=True, bgcolor="black", opacity=0.85)

    views_container = {}

   # ==========================================
    # 【配置区域】菜单管理
    # 说明：
    # 1. label: 菜单显示的文字
    # 2. icon: 默认状态下的图标 (使用 ft.icons.XXX 的字符串名称)
    # 3. selected_icon: 被选中时的实心图标
    # 4. view_class: 对应的视图类名 (注意不要加括号，只写类名)
    # 5. 调整顺序：直接移动列表项的位置即可
    # 6. 隐藏菜单：将对应的字典块注释掉即可
    # ==========================================
    MENU_CONFIG = [
        # --- 首页 ---
        {
            "label": "首页",
            "icon": "home_outlined",
            "selected_icon": "home",
            "view_class": HomeView
        },
        # --- 系统设置 (特殊：内部有回调函数处理逻辑) ---
        {
            "label": "设置",
            "icon": "settings_outlined",
            "selected_icon": "settings",
            "view_class": SettingsView
        },
        # --- 业务功能 ---
        # {  # 【已隐藏】高级改文
        #     "label": "高级改文",
        #     "icon": "edit_note_outlined",
        #     "selected_icon": "edit_note",
        #     "view_class": RewriteView
        # },
        {
            "label": "文案分镜",
            "icon": "content_cut_outlined",
            "selected_icon": "content_cut",
            "view_class": SplitterView
        },
        {
            "label": "提示词推理",
            "icon": "dashboard_outlined",
            "selected_icon": "dashboard",
            "view_class": StoryboardView
        },
        # {  # 【已隐藏】漫剧剧本
        #     "label": "漫剧剧本",
        #     "icon": "menu_book_outlined",
        #     "selected_icon": "menu_book",
        #     "view_class": ComicView
        # },
        {
            "label": "Sora2 视频",
            "icon": "movie_creation_outlined",
            "selected_icon": "movie_creation",
            "view_class": MediaView
        },
        {
            "label": "Veo3 视频",
            "icon": "video_library_outlined",
            "selected_icon": "video_library",
            "view_class": VeoView
        },
        {
            "label": "Nano 绘画",
            "icon": "palette_outlined",
            "selected_icon": "palette",
            "view_class": NanoView
        },
        {
            "label": "多人配音 Json",
            "icon": "record_voice_over_outlined",
            "selected_icon": "record_voice_over",
            "view_class": TTSView
        },
    ]

    def init_views():
        """
        根据 MENU_CONFIG 动态初始化所有页面
        """
        try:
            views_container.clear()
            content_stack.controls.clear()

            for idx, item in enumerate(MENU_CONFIG):
                view_cls = item["view_class"]
                
                # 特殊处理：SettingsView 需要传入回调函数
                if view_cls == SettingsView:
                    view_instance = view_cls(page, on_theme_updated=refresh_app)
                else:
                    view_instance = view_cls(page)
                
                # 创建容器并放入字典
                # 默认只显示第0个 (idx == 0)
                container = ft.Container(
                    content=view_instance, 
                    visible=(idx == 0), 
                    expand=True
                )
                views_container[idx] = container
            
            # 将所有容器添加到 Stack 中
            content_stack.controls.extend(list(views_container.values()))
            
        except Exception as e:
            err_msg = f"初始化失败: {str(e)}\n{traceback.format_exc()}"
            print(err_msg)
            page.add(ft.Container(content=ft.Text(err_msg, color="red", size=20), padding=50))

    def refresh_app():
        c = settings.theme
        page.bgcolor = c["bg_app"]
        page.theme_mode = ft.ThemeMode.LIGHT if c["mode"] == "light" else ft.ThemeMode.DARK
        
        if settings.background_image:
            bg_image.src = settings.background_image; bg_image.src_base64 = None; bg_image.opacity = 1
            bg_gradient.gradient = None
            bg_overlay.bgcolor = "black" if page.theme_mode == ft.ThemeMode.DARK else "white"
            bg_overlay.opacity = 0.7
        else:
            bg_image.src = ""; bg_image.src_base64 = transparent_pixel; bg_image.opacity = 0
            if c["mode"] == "dark":
                bg_gradient.gradient = ft.LinearGradient(begin=ft.alignment.top_left, end=ft.alignment.bottom_right, colors=["#1a1a1a", "#000000"])
                bg_overlay.opacity = 0.5
            else:
                bg_gradient.gradient = None; bg_gradient.bgcolor = c["bg_app"]
                bg_overlay.opacity = 0
        
        rail.bgcolor = c["bg_surface"]
        rail.indicator_color = c["brand_primary"]
        
        try: page.overlay.clear()
        except: pass
        
        init_views()
        # 刷新后保持在当前选中的 Tab
        switch_tab(None, do_update=False)
        page.update()

    def switch_tab(e, do_update=True):
        idx = rail.selected_index
        
        # 动态循环范围：根据菜单配置的长度
        total_menus = len(MENU_CONFIG)
        
        for i in range(total_menus):
            if i in views_container and views_container[i]:
                views_container[i].visible = (i == idx)
        
        current = views_container.get(idx)
        if current and current.content:
            # 处理 Pickers (文件选择器挂载)
            if hasattr(current.content, 'data') and current.content.data:
                if "pickers" in current.content.data:
                    p = current.content.data["pickers"]
                    real_p = p() if callable(p) else p
                    if real_p and isinstance(real_p, list):
                        for picker in real_p:
                            if picker not in page.overlay:
                                page.overlay.append(picker)
        
        if do_update:
            content_stack.update()
            page.update()

    # 动态生成导航栏菜单
    rail_destinations = [
        ft.NavigationRailDestination(
            icon=item["icon"], 
            selected_icon=item["selected_icon"], 
            label=item["label"]
        ) for item in MENU_CONFIG
    ]

    rail = ft.NavigationRail(
        selected_index=0, 
        min_width=100, 
        bgcolor=c["bg_surface"], 
        indicator_color=c["brand_primary"], 
        group_alignment=-0.9,
        destinations=rail_destinations, # 使用动态生成的列表
        on_change=switch_tab
    )

    page.add(
        ft.Stack([
            bg_gradient, bg_image, bg_overlay,
            ft.Row([rail, ft.VerticalDivider(width=1, color="white10"), content_stack], expand=True, spacing=0)
        ], expand=True)
    )
    
    init_views()
    switch_tab(None, do_update=False)
    page.update()

if __name__ == "__main__":
    import auth
    import sys
    
    if not auth.check_license():
        sys.exit()

    ft.app(target=main, assets_dir="assets")