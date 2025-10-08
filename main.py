import json
import os
import pathlib
import time

from playwright.sync_api import sync_playwright

URL = "https://buaa.yuketang.cn/pro/lms/CTRhhgJSDtg/28447694/studycontent"  # ← 换成你的课程列表页


with sync_playwright() as p:
    browser = p.firefox.launch(headless=True)  #! chrome will bug
    context = browser.new_context(
        user_agent=(
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        viewport={"width": 1440, "height": 900},
        # proxy={"server": "http://127.0.0.1:7890"},
    )
    context.set_default_timeout(600000)
    context.add_init_script("""
    Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
""")
    page = context.new_page()
    try:
        with open("./cookies.json") as f:
            cookies = json.load(f)
    except FileNotFoundError:
        cookies = []
    page.context.add_cookies(cookies)
    page.goto(URL)
    if page.url != URL:
        input("登录完成后按回车继续...")
        cookies = page.context.cookies()
        pathlib.Path("cookies.json").write_text(json.dumps(cookies))
        print("已保存 cookies.json")

    page.wait_for_load_state("networkidle")
    while True:
        page.reload()
        page.wait_for_selector(
            "section.section-fr.fr >> div.progress-time >> div >> div"
        )
        cards = page.locator(
            "section.section-fr.fr >> div.content > div > div.content > div"
        ).all()

        found = False
        for card in cards:
            progress_txt = card.locator("div.progress-time >> div >> div").inner_text()
            print(f"检测到进度: {progress_txt}")
            if "已完成" not in progress_txt:
                print("→ 未学完，点击进入")
                card.click()
                found = True
                break

'''        if not found:
            os.system("shutdown /s /t 0") # 自动关机'''

        with page.context.expect_page() as new_page_info:
            pass
        detail_page = new_page_info.value
        detail_page.wait_for_load_state("domcontentloaded")
        print("已跳转到课程详情页")

        # #video-box > div > xt-wrap > xt-videomask
        detail_page.wait_for_selector(
            "#video-box > div > xt-wrap > xt-controls > xt-inner > xt-playbutton",
            timeout=15_000,
        )
        duration = detail_page.wait_for_function(
            "() => {const v=document.querySelector('video')||document.querySelector('vedio');"
            "return v.duration>0 && v.duration<Infinity && v.duration;}"
        ).json_value()
        print(f"视频总时长 {duration:.1f} 秒")

        detail_page.locator("video").evaluate("v => v.play()")
        print("开始挂机播放")

        time.sleep(duration)

        detail_page.wait_for_function(
            "() => document.querySelector('video').ended || document.querySelector('video').currentTime >= document.querySelector('video').duration - 1",
            polling=10000,
        )
        print("视频播放完毕，关闭标签页")
        detail_page.close()

        page.wait_for_load_state("networkidle")
        time.sleep(2)
