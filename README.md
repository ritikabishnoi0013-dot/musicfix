# 🎵 MusicFix

**MusicFix** is an automated music library organizer and metadata repair tool. It cleans up your messy music collection by fixing broken titles, fetching official English song names, organizing files into clean folders, and embedding high-quality album artwork.

Whether you downloaded songs with names like `track_01_final.mp3`, `Artist - Song (Official Video 1080p)`, or native foreign script (Japanese, Korean, Chinese), **MusicFix** identifies the track using audio fingerprints and updates everything automatically.

---

## ✨ Features

* 🆔 **AcoustID Audio Fingerprinting:** Listens to the actual audio in your files to accurately identify songs—even if the file name is completely wrong or empty.
* 🌐 **Official English & Romanized Titles:** Automatically converts non-Latin titles (like Japanese Hiragana/Kanji or Korean Hangul) into official English release names or clean Romanized script.
* 🖼️ **Album Cover Fetcher:** Downloads high-resolution album covers from the Cover Art Archive and embeds them directly inside your `.mp3` files.
* 📁 **Smart Folder Organization:** Automatically arranges your scattered music library into a clean `Artist / Album / Track - Title.mp3` directory structure.
* ⚡ **Fast Multi-Threaded Processing:** Processes large collections of music quickly using parallel processing.

---

## 🛠️ Prerequisites

Before using MusicFix, ensure you have the following installed on your system:

1. **Python 3.10 or newer**
2. **Chromaprint / fpcalc** (Used to generate audio fingerprints):
   * **Fedora:** `sudo dnf install chromaprint`
   * **Ubuntu/Debian:** `sudo apt install libchromaprint-tools`
   * **Arch Linux:** `sudo pacman -S chromaprint`

---

## 🚀 Step-by-Step Installation

### 1. Download or Clone the Repository
Open your terminal and navigate to where you want the project saved:

```bash
git clone [https://github.com/ritikabishnoi0013-dot/musicfix.git](https://github.com/ritika/musicfix.git)
cd musicfix
