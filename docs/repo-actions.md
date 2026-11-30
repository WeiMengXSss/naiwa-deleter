# repo 里的奶蛙动作整理（吃文件相关）

更新：2026-11-29

## 一句话结论

**吃文件要用 `repo/naiwa-pet-v2.5.1/drag.nwp` 的第 0~18 帧**：0 帧闭嘴，1~18 帧把嘴张大，眼睛是正常的。它才是原版里“张嘴等文件/接到文件”的那一段。

之前用 `素材.nwp` 里的 `laugh/0079` 当吃，是错的：那一帧确实张着嘴，但**眼睛是眯起来的**，是“大笑”，不是“吃”。`feed.nwp` 也不是吃，它是鼠标移开后 1 秒的“发蔫”表情，单帧，没有咀嚼。

![吃动作的正确帧](img/eat_open_chew.png)

左边三帧是 `drag.nwp` 的 0 / 9 / 18：闭嘴 → 张开 → 张大；右边两帧是用 18 / 0 交替做的咀嚼。

## 已经采用的素材

| 动作 | 来源 | 帧 | 源 fps | 说明 |
|---|---|---|---|---|
| `walk` | `naiwa-desktop-pet/walk.nwp` | 8 帧（0~7） | 10 | 朝左的 8 帧循环；向右走时镜像 |
| `laugh` | `naiwa-pet-v2.5.1/素材.nwp` 的 `laugh/` | 25~160（136 帧） | 30 | 捧腹大笑；第一次和确认后都用 |
| `idle` | 同一包 `laugh/0000` | 1 帧 | — | 闭嘴站立；吃完/拒绝后落地用 |
| `eat_open` | `naiwa-pet-v2.5.1/drag.nwp` | 0~18（19 帧） | 15 | 闭嘴 → 慢慢张大嘴；正常眼睛 |
| `eat_chew` | 同包 `drag/0018` 与 `drag/0000` | `[18,0,18,0,18,0]`（6 帧） | 12 | 用原包张口/闭嘴帧交替，做 3 次咀嚼 |
| `point` | `NaiJia/角色/奶蛙/定格.png` | 1 帧 | — | 高清指向姿势，1117×1408 |
| `ask` | 同上，绕脚底旋转 8° | 1 帧 | — | 歪头问「是它吗？」 |

### 为什么 `eat_open` 取 0~18，而不是原版的 1~19

原版 C# 的 `Renderer.cs` 在 `HoverOpen` 状态里这样取帧：

```csharp
int num20 = (int)((m.Clock - m.HoverStart) * 15.0);
if (num20 >= 19) num20 = 18;
Draw(assets.Drag.Frame(1 + num20), ...);
```

也就是 `drag` 的 **1~19 帧**，循环停在 19。第 19 帧开始身体已经有一点转向，20 帧以后是转身/转圈。本项目要的是“先闭嘴、再张嘴、停住等文件”，所以从 **0 帧（闭嘴）** 开始，到 **18 帧（最大张嘴、身体还没转走）** 结束。

![drag 0~29 帧](img/drag_0_29.png)

0 帧闭嘴；1~18 帧张嘴；19~21 帧嘴还开但身体开始转；22 帧以后嘴合上、转走。30 帧之后是 8 秒的转身/转圈，不是咀嚼。

## 明确不能用于“吃”的动作

| 素材 | 尺寸 / 帧率 | 实际内容 | 原版用途 | 为什么不能当吃 |
|---|---|---|---|---|
| `feed.nwp` | 426×618，1 帧 | 低头、垂手、表情发蔫 | `OnHoverLeave` 后 `FeedStart`，只显示 1 秒的 `Feeding` 表情 | 单帧、不张嘴、没有咀嚼；它是“摸完后的反应” |
| `hold.nwp` | 328×618，1 帧 | 双手抱在胸前、小嘴微张 | 被拎起/悬空时的 `Holding` | 是“被抱”，不是“吃” |
| `hunger.nwp` | 426×618，1 帧 | 跪坐、乞讨 | 饥饿值 < 3 时的 `Hungry` | 乞讨姿势 |
| `fat.nwp` | 618×618，1 帧 | 胖袋鼠（有耳朵/尾巴） | 吃满 10 个文件后 `Fat` | 模型明显不同；单次吃不应变胖 |
| `sad.nwp` | 454×618，1 帧 | 坐姿、难过 | 难过状态 | 不张嘴 |
| `rest.nwp` | 410×618，30 帧 @20fps | 睡觉 | 睡眠 | 不张嘴 |
| `rest2.nwp` | 618×356，1 帧 | 躺卧 | 睡眠 | 不张嘴 |
| `dance.nwp` | 128×186，100 帧 @15fps | 群舞 | 吃完后 `Dance` | 低清、不是主体吃动作 |
| `head.nwp` | 502×678，1 帧 | 头部特写 | 摸头/双击头 | 只有头 |
| `seq.nwp` | 618×618，3 帧 | 0 指向、1 生气、2 打电话 | 双击头的三阶段 `HeadSeq` | 不是吃；只借了“指向”姿势 |
| `eye_art.nwp` | 3 张贴图 | 眼珠左右/空白 | 眼球跟随 | 不是身体动作 |
| `idle_gif.nwp` | 358×618，194 帧 @12.5fps | 像素风待机小动作 | 待机 | 低清、风格和主体不一致；本项目 idle 改用 `laugh/0000` |

![feed / hold / hunger / fat 对照](img/states_not_eat.png)

这四张经常被误认为“吃”：feed 是发蔫，hold 是被抱，hunger 是乞讨，fat 是吃满 10 个后的胖袋鼠。

## 原版到底怎么“吃”

`naiwa-desktop-pet` 的 `PetWindow.OnFileDrop` 并没有做“文件飞进嘴里”的动画，它的实际流程是：

1. 文件拖到奶蛙身上；
2. 立刻调用 `RecycleFiles` 把文件进回收站；
3. `Motion.StartDrag(now, drag.Duration)`，播放整段 `drag.nwp`（120 帧、8 秒）：张嘴 → 转身 → 转圈；
4. 饥饿值 +1；不足 10 时 `StartDance()` 并气泡「谢谢你！！」；到 10 时 `StartFat()` 变胖袋鼠。

所以 repo 里**没有现成的“咀嚼循环”**。它只有：
- `drag` 0~18 的“张嘴段”；
- `drag` 0 的“闭嘴”；
- `drag` 30 以后的“转身/转圈”；
- `feed` 的单帧“发蔫”，不是咀嚼。

本项目要的是“文件飞到嘴边 → 嚼几下 → 咽下去”，因此在原版素材基础上做了两个重组：
- `eat_open`：`drag` 0~18，负责“张嘴接住”；
- `eat_chew`：`drag` 18（张）和 `drag` 0（闭）交替 3 次，负责“咀嚼”。

没有新画一帧，也没有拿大笑帧冒充吃。

## 原版各状态对应的素材

| 状态 | C# 字段 | 素材 | 触发 |
|---|---|---|---|
| 待机 | `IdleStart` / `laugh/0000` | `素材.nwp` 第 0 帧 | 默认站立 |
| 走路 | `Walking` | `walk.nwp` | 随机走动/被召唤后走 |
| 大笑 | `Playing` | `laugh/` | 单击/双击 |
| 被拎起 | `Holding` | `hold.nwp` | 鼠标按住拖拽 |
| 张嘴等文件 | `HoverOpen` | `drag.nwp` 1~19 | 文件悬停在奶蛙上方 |
| 文件放下 | `Dragging` | `drag.nwp` 0~119 | 文件 drop 到奶蛙身上 |
| 摸完发蔫 | `Feeding` | `feed.nwp` | 鼠标移开，持续 1 秒 |
| 饿了 | `Hungry` | `hunger.nwp` | 饥饿值 < 3 |
| 吃满 10 个 | `Fat` | `fat.nwp` | 饥饿值到 10 |
| 睡觉 | `Sleeping` | `rest.nwp` / `rest2.nwp` | 长时间无操作 |
| 难过 | `Sad` | `sad.nwp` | 特定失败/状态 |
| 群舞 | `Dancing` | `dance.nwp` | 文件回收成功后 |
| 摸头 | `HeadPoking` | `head.nwp` | 双击/摸头 |
| 头三阶段 | `HeadSeq` | `seq.nwp` | 连续双击头 |

## 本项目的动作链

```
walk（12fps，从屏幕边跑到文件旁）
  → laugh1（1~3 秒，30fps）
  → ask（指向文件 + 歪头 8° + 「是它吗？」+ 是/不是）
  → laugh2（确认后 2.6~3.8 秒，30fps）
  → eat_open（drag 0~18，15fps）
  → 文件图标飞向嘴（650ms）
  → eat_chew（drag 18/0 交替，12fps，500ms）
  → swallow（进回收站 + 「嗝～」+ idle）
  → leave（12fps，跑出屏幕；单次表演窗口关闭，常驻托盘继续待命）
```

点「不是」：不删文件，说一句「那算了～」，直接 leave。

## 帧率实测

之前看起来掉帧，主要不是素材帧率低，而是 Windows 下 Qt 的默认 `CoarseTimer` 把 33ms 的计时拖到了约 46ms，导致 30fps 的笑实际只有约 21fps。现在已经：

- `ClipView` 的动画计时器改成 `PreciseTimer`；
- `CACHE_FRAMES` 从 48 提到 200，整段 136 帧大笑不会被挤出缓存、反复读盘+缩放；
- 走路播放从 10fps 提到 12fps（原版 C# 也是 12fps）。

实测（同一套 demo 流程，按 `frameChanged` 时间戳统计）：

| 阶段 | 目标 fps | 实测 |
|---|---|---|
| walk | 12 | 约 12.3 |
| laugh1 / laugh2 | 30 | 约 30.4 / 30.3 |
| eat_open | 15 | 约 14.9 |
| eat_chew | 12 | 约 12.0 |
| leave | 12 | 约 12.1 |

大笑的 30fps 是源 `素材.nwp` 的上限；走路、吃、咀嚼分别受 8 / 19 / 6 张源帧限制。试过用光流和交叉淡化把 15fps 插成 30/60fps，角色边缘会出现明显重影（见 `build/ref/walk_flow_interp.png`、`eat_flow_interp.png`），所以没有采用；现在是把源帧按原生帧率稳定播完，而不是虚标帧率。

## 三个 repo 的取舍

| repo | 内容 | 用途 |
|---|---|---|
| `naiwa-desktop-pet` | C# 源码 + 完整行为逻辑 + `walk/feed/hold/hunger/fat/sad/rest/seq/head/dance` 等单动作包 | **行为参考的第一优先**；走路、状态机、右键逻辑都看它 |
| `naiwa-pet-v2.5.1` | 426×618 的高清 `素材.nwp`（422 帧大笑）和 `drag.nwp`（120 帧张嘴/转身） | **画面素材的第一优先**；laugh、idle、eat_open、eat_chew 都来自它 |
| `NaiJia` / `Naiwa` | 288×368 的低清 `素材.nwp`；`NaiJia/角色/奶蛙/定格.png` 是 1117×1408 高清指向图 | 低清帧不用；只用高清 `定格.png` 做 point/ask |

## 重新生成 / 预览

```powershell
python scripts\prepare_naiwa_assets.py --preview
```

会重新生成 `assets/naiwa/`（walk、laugh、idle、eat_open、eat_chew、point、ask）以及 `build/naiwa_preview.png`。

单独看吃动作：

```powershell
python tests\demo_shots.py --seed 5
```

截图在 `build/shots2/`，`5_eat.png` 是张嘴+文件飞入，`5b_chew.png` 是咀嚼。
