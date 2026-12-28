<p align="center"><img src="assets/banner.svg" alt="Desktop Snow" width="100%"></p>

<p align="center">
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6" alt="Windows">
  <img src="https://img.shields.io/badge/macOS-supported-000000?logo=apple" alt="macOS">
  <img src="https://img.shields.io/badge/Python-PySide6-3776AB?logo=python&logoColor=white" alt="Python">
</p>

## ✨ See it move
<p align="center"><img src="assets/demo.gif" alt="Snow piling and collapsing under the pointer" width="100%"></p>
<p align="center"><sub>Demo rendered by the app’s own drawing code on a mock desktop.</sub></p>

## 💙 Why I created this
I love snow effects. The apps I use every day, like LeetCode, Google and Claude, have a way of adding little seasonal animations that make an ordinary screen feel alive. Those small moments are trending, and I always caught myself stopping to watch and play with them.

Then I thought: **why should the snow stay inside one app? What if it could fall on my whole desktop, and what if I built it myself?**

So I did. Desktop Snow lets it settle on your windows, crumble when you touch it and keep drifting while you code, study or just take a break. I made it for snow lovers like me, and for friends who enjoy a bit of magic on their screen.

<sub>An independent personal project, not affiliated with or endorsed by LeetCode, Google or Anthropic.</sub>

## ❄️ Features
- **Soft piles** that build up on your windows, taskbar or Dock
- **Touch to collapse:** hover to crumble a pile, click for a bigger drop
- **Gentle drift:** flakes move away from your pointer
- **One-click control** from the tray or menu bar

## 📸 Preview
| Snow settled | Hover to collapse | Another pile falls |
|---|---|---|
| ![Settled snow](assets/snow-piled.png) | ![Collapse](assets/screenshot.png) | ![Second collapse](assets/second-collapse.png) |

## Get it
Open the **[Actions](https://github.com/shankar-irla/desktop-snow/actions)** tab, pick the latest successful **Build apps** run and download the file for your system (GitHub login needed).

- **Windows:** unzip and run `DesktopSnow.exe`.
- **Mac (Apple silicon):** unzip until you see `DesktopSnow.app`. It is unsigned, so if macOS blocks it, go to **System Settings > Privacy & Security** and choose **Open Anyway**.

Or run from source:

```bash
pip install -r requirements.txt
python desktop_snow.py
```

---

<p align="center">
  <b>Designed &amp; developed by I G Siva Shankar and Vivek Chittibothula</b><br>
  <a href="https://shankar-irla.vercel.app/">Portfolio</a> · <a href="https://github.com/shankar-irla">GitHub</a>
</p>
