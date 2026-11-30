# Time Anchor v2.2.0：时区由你说了算

这一版改的都是细节，没有新功能。一句话概括：**时间锚现在按你说的时区看表，并修了几个让它偶尔“走神”或“卡住”的小毛病。**

## 改了什么

### 1. 时区由你自己定

以前 Claude Code 版和网页版固定按台北时间（UTC+8）。人在别的时区，AI 看到的钟点就是错的。

现在第一次安装时，AI 会先问你：**你按哪个时区过日子？** 你说什么，就按什么。很多人开着代理，电脑时间不一定准；有人人在国外，作息却跟着国内。所以时间锚不去猜，只听你的。

- 你说“台北时间”，就按台北时间。
- 你说“美国东部时间”，就按美国东部时间，夏令时也会自动跟着切换。
- 你没说，就先用电脑自己的时间。安装器会提醒帮你安装的 AI 回头来问你。

以后想换时区，带上新时区再装一次就行。

### 2. 闲聊里问时间，AI 能稳定注意到了

以前在普通聊天里用英文问 “what time is it”，或者问“礼拜几”，AI 不一定会被提醒去看表，要碰运气。现在每次都会提醒。

### 3. 记录坏了不会再一直报错

时间锚给每个对话存一个很小的时间记录文件。万一这个文件损坏了（比如写到一半断电），以前这个对话里时间锚会一直报错。现在它会自动重新记一份。

### 4. 安装器更能扛

有些编辑器保存的配置文件开头会多一个看不见的标记（BOM），以前安装器读到它会直接报错退出。现在能正常读了。

### 5. 两处文字更正

- 一句提示还写着“在代码项目里保持安静”，但上一版起已经不是这样了，改掉了。
- 时区固定成偏移量时（比如 `+08:00`），提示里会把时区重复写两遍。现在只写一遍。

## 已经在用的人，怎么升级

更新仓库后，在你用的那个版本的目录里重新运行安装器：Codex 版在仓库根目录，Claude Code 版在 `claude-code/`。带上你的时区：

```bash
python install_hook.py --timezone=Asia/Taipei
```

**特别提醒 Claude Code 版的老用户：** 以前是固定台北时间。升级时如果不带 `--timezone`，会改用电脑自己的时间。想继续按台北时间，就加上 `--timezone=+08:00`。

时区可以这样写：

| 写法 | 意思 |
|------|------|
| `Asia/Taipei`、`America/New_York` | 地区名称，夏令时自动切换 |
| `+08:00`、`-05:00` | 固定偏移，不跟夏令时变（负数要写成 `--timezone=-05:00`） |
| `local` | 用电脑自己的时间 |

Windows 上用地区名称，需要先运行一次 `pip install tzdata`，安装器缺这个会直接告诉你。用固定偏移的话什么都不用装。

装完重启客户端。原有的时间记录都会保留，不会清空。

网页版没有安装器，更新 `web/skills/time-anchor/SKILL.md` 就行。网页版里，AI 也会先问你按哪个时区。

## English summary

- The timezone is now the user's choice: `install_hook.py --timezone=<IANA name | +08:00 | local>`. Skills ask on first install; unset means system time. Claude Code and web editions are no longer pinned to UTC+8. Claude Code users who want the old behaviour: `--timezone=+08:00`.
- Ordinary chat raises the attention cue for direct time questions ("what time is it", "礼拜几").
- A damaged per-conversation state file is rewritten instead of breaking the hook.
- Installers accept settings files with a UTF-8 BOM.
- Fixed an outdated reader error message and a duplicated timezone label.

Python 3.10 or newer is required; IANA names on Windows need `tzdata`. Snapshot format and location are unchanged.
