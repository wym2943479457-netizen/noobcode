from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import time


def setup_driver():
    q1 = Options()
    q1.add_argument('--no-sandbox')
    q1.add_argument('--mute-audio')
    q1.add_experimental_option('detach', True)
    q1.add_experimental_option('excludeSwitches', ['enable-automation'])
    a1 = webdriver.Chrome(service=Service('chromedriver.exe'), options=q1)
    return a1


a1 = setup_driver()
a1.get('https://www.yuketang.cn/web')
time.sleep(10)

input("请在浏览器登录并点进对应课程主页（目录页面），然后回车：")

# 切到学习报告页
try:
    report_tab = a1.find_element(By.XPATH, '//*[@id="tab-student_school_report"]')
    report_tab.click()
    print("已进入学习报告页")
    time.sleep(2)
except Exception as e:
    print("未找到'学习报告'tab", e)
    a1.quit()
    exit()

total_items = len(
    a1.find_elements(By.XPATH, '//*[@id="pane-student_school_report"]/div/div[2]/section[2]/div[2]/ul/li'))
print(f"共检测到 {total_items} 个小节。")

for idx in range(1, total_items + 1):
    try:
        li_xpath = f'//*[@id="pane-student_school_report"]/div/div[2]/section[2]/div[2]/ul/li[{idx}]'
        li = WebDriverWait(a1, 5).until(
            EC.presence_of_element_located((By.XPATH, li_xpath))
        )

        if "已完成" not in li.text:
            print(f"\n第 {idx} 个小节未完成，开始处理...")
            video_span = li.find_element(By.CLASS_NAME, "name-text")

            before_windows = a1.window_handles.copy()
            video_span.click()
            time.sleep(3)

            after_windows = a1.window_handles
            new_tabs = [w for w in after_windows if w not in before_windows]
            if not new_tabs:
                print("未检测到新标签页，跳过。")
                continue
            a1.switch_to.window(new_tabs[0])

            # ========== 视频页面操作 ==========
            try:
                time.sleep(3)  # 等待页面加载

                # 1. 点击播放按钮
                try:
                    play_btn = WebDriverWait(a1, 5).until(
                        EC.element_to_be_clickable((By.XPATH, '//*[@id="video-box"]/div/xt-wrap/xt-bigbutton'))
                    )
                    play_btn.click()
                    print("已点击播放按钮")
                    time.sleep(1)
                except:
                    print("播放按钮未找到或已自动播放")

                    # 设置2倍速 - 强制锁定 playbackRate 方案
                try:
                    # 1. 先按你原来的方式点击 UI（让播放器内部认为倍速已改，避免报错）
                    speed_btn = WebDriverWait(a1, 5).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, 'xt-speedvalue.xt_video_player_common_value'))
                    )
                    ActionChains(a1).move_to_element(speed_btn).perform()
                    time.sleep(1)
                    option_2x = WebDriverWait(a1, 5).until(
                        EC.element_to_be_clickable((By.XPATH, "//li[text()='2.00X']"))
                    )
                    ActionChains(a1).move_to_element(option_2x).click().perform()
                    print("已通过 ActionChains 点击 2.00X")

                    # 2. 关键：强制锁定 video 的 playbackRate 为 2.0，并持续监控
                    a1.execute_script("""
                           var video = document.querySelector('video');
                           if (video) {
                                
                               var originalDescriptor = Object.getOwnPropertyDescriptor(HTMLMediaElement.prototype, 'playbackRate');

                               // 劫持该 video 对象的 playbackRate 属性
                               Object.defineProperty(video, 'playbackRate', {
                                   get: function() {
                                       return this._forcedRate || 2.0;
                                   },
                                   set: function(value) {
                                       // 不管播放器想设置成什么，都强制改为 2.0
                                       this._forcedRate = 2.0;
                                       // 可选：同时调用原生 setter 保证底层实际生效
                                       if (originalDescriptor && originalDescriptor.set) {
                                           originalDescriptor.set.call(this, 2.0);
                                       }
                                   }
                               });
                               // 触发一次设置
                               video.playbackRate = 2.0;

                               // 额外加一个轮询，防止播放器通过其他方式（如直接修改内部变量）绕过劫持
                               setInterval(function() {
                                   if (video.playbackRate !== 2.0) {
                                       video.playbackRate = 2.0;
                                   }
                               }, 200);
                           }
                       """)
                    print("已强制锁定播放速率为 2.0X")

                    # 验证一下是否生效
                    rate = a1.execute_script("return document.querySelector('video').playbackRate")
                    print(f"当前视频 playbackRate: {rate}")

                except Exception as e:
                    print(f"倍速设置失败：{e}")


                # 3. 等待视频结束
                print("等待视频播放结束...")
                video = a1.find_element(By.TAG_NAME, 'video')
                WebDriverWait(a1, 600).until(
                    lambda d: d.execute_script("return arguments[0].ended", video)
                )
                print("视频播放结束")

            except Exception as e:
                print(f"视频处理出错：{e}")

            # 关闭视频页，切回主窗口
            a1.close()
            a1.switch_to.window(before_windows[0])
            time.sleep(2)

        else:
            print(f"第 {idx} 个小节已完成，跳过。")

    except Exception as e:
        print(f"处理第 {idx} 个小节时异常：{e}")
        if len(a1.window_handles) > 1:
            a1.close()
            a1.switch_to.window(a1.window_handles[0])
        continue

print("\n所有小节处理完毕")
a1.quit()