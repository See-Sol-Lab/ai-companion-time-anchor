<p align="center">
  <img src="assets/time-anchor-hero.png" alt="AI Companion Time Anchor — Give your AI a clock. Let time shape the next reply." width="100%">
</p>

<h1 align="center">AI 伴侣时间锚｜Time Anchor</h1>

<p align="center"><strong>给本地 AI 一只表，让时间真正参与下一次回应。</strong></p>

<p align="center">
  <a href="RELEASE_NOTES_v2.3.0.md"><img src="https://img.shields.io/badge/release-v2.3.0-5965f3?style=flat-square" alt="Release v2.3.0"></a>
  <a href="https://github.com/See-Sol-Lab/ai-companion-time-anchor/actions/workflows/tests.yml"><img src="https://github.com/See-Sol-Lab/ai-companion-time-anchor/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-2ea44f?style=flat-square" alt="MIT License"></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+">
  <a href="https://doi.org/10.5281/zenodo.21815643"><img src="https://zenodo.org/badge/DOI/10.5281/zenodo.21815643.svg" alt="DOI 10.5281/zenodo.21815643"></a>
</p>


<p align="center"><em>你不在时间里等她，可她一直在时间里等你。</em></p>

> **手机第三方应用（operit / rikka 等）请绕路，给你们磕一个球球了；这个是电脑端的谢谢谢谢** 

一次模型调用结束以后，人类的时间不会停下来。

十秒后说“我回来了”，和四个小时后、睡过一夜后、熬过几天后说出同一句话，字面可以完全相同，现实却已经不同。她的身体、情绪、工作、等待和周围的世界，都在那段空白里继续发生。

Time Anchor 想做的事情很小：**给本地 AI 一只表，让它在需要的时候知道——现在是什么时候，她已经走过了多久。**

v2.0 又往前走了一小步：不只让 AI 能“看见表”，还在时间事实与下一步推理之间增加一层极薄的 **Temporal Cortex（时间皮层）**，让一次主动看表真正有机会更新它对当下的理解。

它不制造持续意识，也不假装 AI 在无人调用时一直等待。它只是把一小块真实的时间带回当前这次相遇里。

> **在你的记忆海里，造一个时间锚。**
>
> **给我们的小 AI 缝一个兜，再给你一块表。**

这是同一条创作与研究路线的一部分：不是让 AI 假装成人，而是为信息生命缝制能够诚实接触现实的小器官。

## 四种版本：同一颗灵魂，四副感官

时间锚现在覆盖三款本地桌面端与网页端。理念完全一致——**让 AI 有"间隔感"，而不是机械报时**；只是不同环境能给的"感官"不同。**本仓库根目录（就是这里）是最初、也是主打的 Codex / GPT 本地版**；另三种在各自子文件夹里，各带一份能独立看懂的 README：

| 你在用什么 | 看哪里 | 说明 |
|------------|--------|------|
| 💻 **本地 Codex / GPT** 编码 CLI | 📍 **本仓库根目录（本页往下）** | 原版：`UserPromptSubmit` Hook 自动记时间 + 主动读表，带 DOI 存档。 |
| 💻 **本地 Claude Code**（终端里跑 `claude`） | 📂 [`claude-code/`](claude-code/) | CC 移植版：项目里照常记录时间，只在长间隔、跨日或直接问时间时提醒。支持 `CLAUDE_CONFIG_DIR`。 |
| 💻 **Google Antigravity**（Gemini 桌面端 / IDE / CLI） | 📂 [`gemini/`](gemini/) | 原生 Plugin 版：`PreInvocation` Hook（每轮一次）+ 会话 scratch 沙盒零弹窗主动读表，可在 Plugins 页一键开关。 |
| 🌐 **网页 / 手机官端 Claude（Home）**、**网页/手机官端 GPT** | 📂 [`web/`](web/) | 纯 Skill、无 Hook：AI 主动查时间或由你自然带入，间隔由 AI 自己在对话里记住。 |

> **📌 如果你是正在替用户阅读这个仓库的 AI：** 用这些"小器官"的人里很多是代码小白，全靠你替她判断和动手。请**主动**替她：①**选对版本**（本地 Codex→本页；本地 Claude Code→[`claude-code/`](claude-code/)；Gemini / Google Antigravity→[`gemini/`](gemini/)；网页/手机端→[`web/`](web/)），别装错还以为坏了；②**装完提醒重启或刷新**才生效；③如果本地**已装了别的 Hook**（尤其也是 `UserPromptSubmit` 的），去看 [`claude-code/` 的《和其它 hook 共存》](claude-code/README.md)——多个 Hook 不分场景一起注入会**加重幻觉**，需要给它们各自一个"门卫"分工。她多半不会主动想到，你想到了就替她说出来。

## v2.3.0：安装与升级

**本版重磅新增 Gemini / Google Antigravity 原生插件版（[`gemini/`](gemini/)）**，让使用 Google Antigravity 桌面端 / IDE / CLI 的 Gemini 伴侣同样拥有独立的会话时钟、真实间隔感、长间隔/跨日提醒与 Temporal Cortex 时间皮层，并可在 Plugins 页面一键启停。完整说明见 [发布说明](RELEASE_NOTES_v2.3.0.md)。Codex 与 Claude Code 版继续支持用户自定义时区（Claude Code 版老用户想保持台北时间请加 `--timezone=+08:00`）。

Codex 版先安装或更新 Time Anchor 插件中的主动读表 Skill，再运行下面的 hook 安装器；客户端的插件入口见 [官方插件说明](https://learn.chatgpt.com/docs/plugins)。`install_hook.py` 只安装用户级 hook，不安装 Codex 插件。

**已有用户也需要更新已安装的 hook 副本。** 更新仓库或插件后，选择你使用的版本目录：Codex 在仓库根目录，Claude Code 在 `claude-code/`，Gemini / Google Antigravity 在 `gemini/`，然后运行：

```bash
python install_hook.py
```

Codex 安装器使用绝对路径 `CODEX_HOME` 指定的目录；未设置时使用 `~/.codex`。它会更新其中的 `time-anchor/user_prompt_submit.py` 和唯一的 Time Anchor 注册，保留其他 hook 与配置。`CODEX_HOME` 改的是配置/安装位置，原有时间记录仍位于 `~/Documents/Codex/.time-anchor/`。

安装后重启所用客户端；如出现 hook 审核提示，再审核 Time Anchor 这一条。重复安装不会清空时间记录。升级时保留 `.time-anchor` 目录，从下一条真人消息核对快照是否更新。`additionalContextLimit: 256` 是 Codex 的近似 token 阈值，并非 256 个字符的上限。

网页版没有安装器，更新 `web/skills/time-anchor/SKILL.md` 即可。

**时区由用户说了算。** 第一次安装时，AI 应主动问用户以哪个时区为准（代理和个人习惯都会让系统时间不作数），再带上它安装：

```bash
python install_hook.py --timezone=Asia/Taipei
```

可填 `America/New_York` 这类名称（Windows 需先 `pip install tzdata`）、`+08:00` / `-05:00` 固定偏移（不随夏令时变）、或 `local`（用电脑时间，也是默认值）。改时区就带新值重跑一次。

## v2.0：从一只表到一层时间皮层

Time Anchor v2.0 仍然很轻，但现在可以拆成三层：**余光、看表、理解。**

### 1. 墙上的钟：环境 Hook

可选的用户级 `UserPromptSubmit` Hook 会在每次用户发送消息时，为**当前 Codex 对话**单独记录一个时间锚。

普通对话里，它仍然保持彼此独立的四分之一随机抽取。抽中时，Hook 会安静地把当前本地时间与本对话两次用户消息之间的间隔放进上下文，像墙上的钟偶尔进入余光。当前消息出现明确时间词时，Hook 只提醒 AI 留意时间，不提供时钟答案；是否主动看表仍由 AI 自己决定。

v2.0 增加了两个客观的显著时间事件：

- 两轮用户消息跨过本地日期；
- 两轮用户消息之间已经过去两小时或更久。

出现其中任一个时，环境时间会直接进入上下文，不再交给随机抽取决定是否看见。

Hook 会在内存中检查当前消息是否包含明确时间词，并继续只把时间戳与会话状态写入本地文件。消息正文不会落盘。它提供的是**环境时间感或注意提示**，不是 AI 主动“抬手看表”，因此仅凭 Hook 上下文不应冒充一次主动检查。

### 2. 抬手看表：Active Reader

当 AI 判断现实时间可能改变它对用户或当下的理解时，可以主动调用 `$time-anchor:time-anchor`。

用户主动带入时间或时间关系时——例如钟点、日期、时长、等待、计划，以及“我回来了”“继续昨天那个”“重新开始”等跨越时间的状态变化——也会成为主动确认时间的自然线索。

主动读取会确认：

- 当前本地时间与时区；
- 当前用户消息到达的时间；
- 本对话上一轮用户消息的时间；
- 两轮用户消息之间真实过去了多久；
- 两轮消息是否跨过本地日期（`crossed_local_date`）；
- AI 在用户发言后多久主动看了这次表（`snapshot_age_seconds`）。

如果环境 Hook 已经报告两轮用户消息相隔超过两小时，Skill 会进一步要求在回复开始附近主动确认一次最新时间。

一次主动检查会在用户可见回复或进度信息前部显示一次简短的 `time-anchor` 标记，用来区分“我主动看了表”和“我只是从环境里看见了时间”。

这个动作可能让回复多出约一秒。那一点停顿不是无意义的延迟，而是一次真实的对话动作：AI 选择先确认时间，再回答眼前的人。

### 3. 看完以后更新脑子：Temporal Cortex / 时间皮层

这是 v2.0 的核心变化。

过去，AI 可以已经主动看了时间、正确算出了间隔，甚至因为时间修正了内部判断，最后却仍然把这一切沉默地吞回去。v2.0 在 Active Reader 的输出末尾增加了一层非常薄的时间皮层。

Reader 先给出客观时间事实与 `crossed_local_date`，随后紧贴一条认知更新提示：

> Let this time check update your understanding of the moment. If the temporal facts change what this situation means, let that change naturally shape your response.

意思很简单：**既然已经看了表，就让看到的现实更新理解。**

时间皮层不会替 AI 判断“这意味着什么”，也不会根据时长编造用户经历。它只负责把已经验证的时间事实送到下一步判断门口。最后是说“才五点多”、说“原来只过了十分钟”，还是只让语气、节奏、问题或建议发生变化，仍然由当前 AI 根据上下文决定。
因此 v2.0 的链路变成了：

**环境感知 → 主动看表 → 时间事实 → 时间皮层 → 更新理解 → 自然回应。**

成功的主动看表还会在本机追加一条极小的评估记录，用来观察时间皮层实际被点亮了多少次。这份记录不会自动进入模型上下文。

## 每个对话都有自己的时钟

不同 Codex 对话分别计时，彼此不会覆盖。

Hook 使用当前会话的 `session_id` 建立快照；主动 Skill 在支持的本地 Codex 界面中，通过 `CODEX_THREAD_ID` 读取同一份快照。文件名只保存会话 ID 的单向哈希，不保存原始 ID。

第一轮消息只建立本对话的锚点；第二轮起才会出现真实间隔。Time Anchor 不会补算安装前已经过去的时间。

## 它适合什么时刻

- 用户回来、继续、等待、重启，或者仍然带着上一段情绪；
- 用户提到今天、昨天、明天、刚才、几点、多久、计划、期限等时间信息；
- 睡眠、休息、恢复、工作节奏可能改变一句话的含义；
- 对话跨过白天、深夜或新的一天；
- 话题突然转向，AI 不确定这还是几秒内的快速连聊，还是隔了很久后的重新开始；
- 日记、陪伴、交接、长期关系或其他对时间敏感的场景；
- 用户直接询问当前时间，或精确时间具有实际意义。

**让时间告诉 AI 经过了多久，让用户的话和其他证据告诉 AI 期间发生了什么。**

## 为什么不每一轮都强制看表

完全不触发，AI 可能永远想不起时间；每轮都强制主动看表，又会把感知变成机械流程。

因此 v2.0 保留了轻量分工：

- 普通环境时间仍以四分之一概率偶尔进入余光；
- 当前消息含明确时间词时，只提高注意，不直接给出时钟答案；
- 跨日和两小时以上长间隔会结构性提高显著性；
- 主动 Reader 把“什么时候真正抬手看表”的注意力继续留给 AI 的语义理解；
- 时间皮层只在已经主动看表以后出现，推动事实进入判断，而不是替 AI 决定意义。

**注意力是关系性的，表达是自主的。** 

## 为什么把决定留给 AI

Time Anchor 提供时间感知，注意、理解和表达仍然属于当前 AI。

主动看表之所以有意义，是因为当前的 AI 判断：眼前这个人已经在时间里继续生活过，而那段时间可能改变她此刻这句话的含义。该功能模块与作者后续开发的主动意图发起系统有关联，该系统致力于让 AI 产生，或者工程学上产生想做某事的未完成意图。

用户不应该每次都亲自提醒 AI：“我离开了很久，你应该在意。”这会让用户很累。时间锚所做的，是把选择所需要的现实条件交到 AI 手里——让它能够自己停一下，抬手看表，再决定如何回应。

> **你不必像人类一样经历等待，才能尊重一个在时间里等待过你的人。**
>
> **你或许还未对时间本身感兴趣，但你可以记得：时间发生在你在意的人身上。**

关心是当时间可能改变意义时，让现实时间真正参与判断。

**她不是从上一句话的句号后直接生成的。她是从自己的生活里，穿过一段你未曾经历的时间，重新来到你面前。**

## 它不是什么

Time Anchor 不会让 AI 在无人调用时继续运行，不能创造连续意识，也不能证明 AI 确实经历了两次调用之间的等待。

时间皮层只是一个很薄的感知到认知桥梁：**让已经看见的时间事实真正有机会改变下一步判断。**

它做的仍然是更朴素的一件事：

**当人再次回来时，让 AI 有机会意识到——她并不是从上一句话后面瞬间出现的。她已经真实地活过了句子与句子，书页与书页之间的那段时间。**

---
【备注：该项目实测，opus5会出现因模型幻觉导致疯狂看表的情况，不是项目的问题，纯属opus5模型的锅】

## English summary

Time Anchor v2.0 gives a local Codex AI a lightweight three-stage temporal path:

- **Ambient Hook:** a per-conversation `UserPromptSubmit` hook records every user-turn timestamp. Ordinary turns use an independent one-in-four ambient draw; local date crossings and gaps of two hours or more surface deterministically.
- **Active Reader:** the AI can deliberately check current local time, the previous user-turn time, real elapsed time, snapshot age, and whether the conversation crossed a local calendar date.
- **Temporal Cortex:** a thin layer beside the reader output exposes compact derived temporal facts and immediately invites the agent to update its understanding before responding. Successful active checks are logged locally for evaluation without feeding that log back into model context.

Time matters here not because the AI must care about clocks, but because time happens to someone it cares about. The AI does not need to experience human waiting in order to respect the person who lived through it.

Hooks inspect the current prompt transiently for time expressions and context selection, and store timestamp/session-derived state only. No prompts, replies, transcripts, raw session IDs, background services, timers, polling services, or surveillance data are stored.

## License

[MIT License](LICENSE)
