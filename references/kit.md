# 星象秘境运行手册

[完整字段示例](../examples/board.json)和[示例字幕](../examples/cues.json)可直接检查分镜结构。示例里的媒体、ASR 和台账路径是占位，不能当作生产证据。[八组题材样例](../examples/programmes.json)给出单重点月运、许愿、清理、行星进入与转向、相位、日食的独立测试输入。先看[题材规则](programmes.md)，再读本页相应小节。星空舞台与纯字幕仍按各自范式打包。

## 一　工具准备

先按[换机说明](../README.md)安装。命令从本期单元工作区执行。SK 指向本技能实际目录。不要在预检中安装依赖或下载权重。先用下面的检查确认模型、字体、Node.js、Canvas、FFmpeg 和 Python 模块正常。

```sh
export SK="${CODEX_HOME:-$HOME/.codex}/skills/xingtu-video-clipping"
export P="$SK/.venv/bin/python"
"$P" -B "$SK/scripts/setup.py" --check
```

## 二　制作路径

切到新单元工作区，以下路径相对镜头表所在目录。先完成[原片转写、完整内容地图、模拟拼接和冻结](editing.md)。把本期原片、原片识别记录、原片词轴、EDL、冻结记录和可选的语速政策填到 `paths.original、source_record、source_asr、edl、freeze、pace`。EDL 的 ranges 使用原速，quote 来自保留段的完整原话。计划核对源文件和词轴的 SHA256、冻结状态与 EDL 哈希。

```sh
"$P" -B "$SK/scripts/pace.py" edl.json --policy pace.json --words transcripts/source_word_level.json
"$P" -B "$SK/scripts/master.py" plan board.json --work paced
"$P" -B "$SK/scripts/master.py" render board.json --work paced
```

- 默认 CPU。Mac 可在 plan 和 render 两次都加 `--decode videotoolbox`。不同解码路径的指纹不同。工具只接受单一音轨和视频轨、9∶16、方形像素、起点接近 0、SDR、恒定帧率、顺序保留、按源帧对齐的范围。画面和人声从同一份 EDL 一次进入目标速度，输出 1080×1920、30 fps、48 kHz 双声道。横片、多机位、旋转、非零起始、变帧率等另在本期工程按真实时间戳制作。不要用改元数据掩盖画幅或同步问题。
- `paced/build/<ID>_clean.mp4`、`paced/verify/clean_render.json`、`paced/clean_asr_manifest.json` 对应此次母版。用[技能内的双识别脚本](../scripts/transcribe_clean_batch.py) 分别执行 Whisper 和 Paraformer 的计划与双识别。写入镜头表中的 master、clean、whisper、paraformer、whisper_stage、paraformer_stage。仅命中来源和输出哈希的缓存能复用。
- 原始 Paraformer 的 result 数组按 text 拼接，仅保留汉字、数字、英文作为校正索引。ledger 具备 source 母版哈希、original、corrected、corrections。每项按原字符 source_range 的左闭右开区间递增，写入 raw、corrected、s、e、evidence、status。只接受 confirmed 或 format。疑点保留 pending_human，核清后再用。较旧的台账不能仅改字段名就认定通过。
- `cues.json` 为单行短波数组。s、e 是新母版上的秒，t 是逐字正文。成对大括号只用于着色。数字、APP 等读法可另加 reading。SRT 用 UTF-8 和每波同一组毫秒时间，去掉强调括号。核对原始 ASR → 校正稿 → 每波 → 独立字幕。路径填 ledger、cues、srt。
- 明确使用自动字速时，所有包装层保持 1× 播放已变速母版。改倍率需另立工作区，重做受影响的识别与时间轴。仅视觉变化直接用这版母版。[字速计算与限制](pace.md)说明了数字、缩写和局部过快时如何处理。

## 三　镜头表

```sh
"$P" -B "$SK/scripts/topics.py" cues.json
"$P" -B "$SK/scripts/pace.py" cues.json --duration "$ACTUAL_SECONDS" --policy pace.json --chapters board.json
"$P" -B "$SK/scripts/story.py" board.json --kit
```

ACTUAL_SECONDS 取母版帧数除以 30。topics 读完整字幕，输出节目与章首候选、星体位置和证据编号。核对标题、前后文及实际画面，再由制作人确定取舍。不要把自动建议视为确认。

| 顶层字段 | 怎样填写 |
|---|---|
| schema、unit、frames | xingtu-story/2、与冻结版本一致的单元号、实际母版帧数 |
| kind、year、zodiac | 见题材样例。monthly 单条设置当期 zodiac。多星座可填 signs 和 sections。涉及精确时间窗时 year 必填。event 或 other 可保留现场及自定义主题 |
| event | 天体事件、许愿或清理封面填 planet、可选 event_sign、other_planet。新月和满月用月亮并明确 phase 为 new 或 full，禁止拿 zodiac 表示天体所在地 |
| signs、sections、all_signs | 讲解对象按当期顺序给出。sections 每项写 sign 和 cue。声明 all_signs 时要有十二个不同对象与相应原话。音乐篇章可单独分组 |
| overview | 有并列概览的月运填第一条和最后一条总览字幕编号组成的数组，含两端。整组用实拍 host，区间按完整镜头划分。兼容旧表时，根据片头后连续的旬别题签和原话识别同组，止于下一章。不把正文分项、许愿步骤或星象专题算入总览 |
| presenter_card | 陈安逸填 `chen-anyi`，历史镜头表只要有陈安逸署名也自动绑定原版四行贴图。路径为 `assets/chen-anyi-intro.png`。开场至少保留 4.2 秒实拍，随后的演示转场需另留 8 帧。图像损坏、错配、转场截断均停止包装。其他讲者不使用此图 |
| edition、name、series、credit | 真实年月或期别、主题、系列短名和已核实的讲者。陈安逸的完整节目必须填 credit 为「陈安逸」。portrait 是原画面左上坐标 x、y 和正方形边长。headroom 为不切头顶的可用高度，内置版型支持 425–650 px，先量再填 |
| hero、cast、art | 专属宽幅题图、3×2 人物、2×2 情景图。星座或事件可省略 hero，自动使用当期图集。白羊专属图仅用于白羊。后两项默认用技能的 portraits.png、stories.png。替换要维持格位角色与实际动作 |
| art_overrides、fonts | 本期可提供 ocean、zodiac、charms、vellum、props、planets 图层。裸文件名从技能 assets 取，自备相对路径加 ./ 或子目录。字体键 XT Heavy、XT Bold、XT Medium、XT Song，优先读取本机阿里巴巴普惠体，缺失时使用安装自带的 Noto Sans SC，衬线使用 Song.ttf 或 Noto Serif SC，覆盖值为本期相对路径或绝对路径 |
| chapters、sound | 每段含 cue、name、score。第一段 cue 为 1，按真实结构递增。可用 dawn、coins、work、duet、home、silence。sound.mode 为 score 或 voice。score 可填 below_voice_db，默认 15.6 dB。voice 直接复制声音轨。不要给纯人声另加动作音 |
| covers | 三种构图各有不同 frame、两段 title 数组、副题 sub、原话区间 evidence。第三张 panel 选择 hero、cast 或情景格 0–3。逐一核对主体、动作、断言和真人表情 |

scenes 按播放顺序完整覆盖每一波。每项写唯一 id、mode、recipe、title、deck、cues、source、beats。cues 为从 1 开始的首末编号，含两端。source 必须逐字来自本段。beats 是本段内严格递增的字幕编号。扩展证据 evidence 可以引用本期早前的月相、事件和指代。实拍设 mode 为实拍，生活示例为演示，天文示意为天象。非实拍需要 before、action、after、silent，写清前态、动作、结果和遮字验收题。首帧始终保留讲者。

| 镜头 | 特有数据与适用范围 |
|---|---|
| front、host、source | front 仅用于开场。无重点时 focus 和 beats 为空。有 1–2 个重点时 beats 为引题和每句的编号，focus 每句分普通和强调两部分，合起来与原波一致。可选 prompt。host 的 motif 可选 moon、planet、folder、coins、book、map、hero。月相需 phase。planet 填天体名和一个 beats 锚点，variant 用 retrograde 或 direct 对准逆行或顺行。原话明确两颗天体先后出现时用 sequence，按出场顺序填 planet 和 other_planet，锚点放在第一颗天体的口播处。source 保留原画，只叠字幕 |
| event-title、event-motion | 给出 event 类别及本期天体信息，至少一个方向锚点，长标题按 break_at 拆分。motion 再加一条 labels 说明。相位和日月食只做双主体题头，精确几何过程按当期另做 |
| sign-title、sign-index | 章名给 sign，原话与题头都要能认出对象。index 只在口播逐个念到各星座时使用，signs 与 beats 一一对应。无需逐个念时保持实拍 |
| moon-window、reference-order | 前者按原话给 phase、两个 beats、两对 dates 与 duration_label。例如日期与时刻成对存为 M月D日、HH:MM。后者两个标签各有一句证据，只在有明确先后时使用 |
| wish-steps、clear-space | steps 每屏 1–4 项，每项一个锚点和一条 step_quotes，允许跨字幕保留完整选择。书桌清理用两个 labels 与收走讲义的锚点。手机、衣柜等对象要另做动作 |
| introduce、narrow、assist、join | 朋友引荐、筛选、得到帮助、共同完成。分别使用 expand / introduces、select / keep、support / deliver、coordinate / combine 作为 intent / transfer。写出 actors。引荐要有 3 位可区分角色和 3 个锚点。参阅[四个方向](../examples/social.json)和[动作库](direction.md) |
| handover、meet、repair | 交接、结识和和解。相应意图与动作是 delegate / accept、encounter / reply、reconcile / embrace。实景图分别对应文件夹交接、在读书场合对话、争执后拥抱。原话不合时不要套图 |
| tempo、route、spend、proofread、save | 排事、三种来源、两笔开销、核对错误、文件留存。每一项都要确认道具与原句。核对镜头需 comparison 两行，每行含短标签和待比较的示例数字，不能冒充真实统计 |
| closing、search | 两个收束点或本期实际说出的品牌与入口。没有这些内容时用实拍结束 |

详见[支持范围和锚点](../scripts/story.py)及[题材校验](../scripts/topics.py)。选不到合适动作时先留真人。可以在本期工程实现新动作并补测试。未实现的 custom- 镜头只能做文本预检，不会伪装为已渲染。

## 四　预览、编码、验收

```sh
"$P" -B "$SK/scripts/sanctuary.py" plan board.json --work package
"$P" -B "$SK/scripts/sanctuary.py" proof board.json --work package
# 核对图样和动作后再执行
"$P" -B "$SK/scripts/sanctuary.py" render board.json --work package
"$P" -B "$SK/scripts/sanctuary.py" verify board.json --work package
```

- plan 只读，报告步骤、指纹前缀与命中状态。proof 生成总览 overview.jpg、需要时的动作拆帧 silent.jpg、关系对照与三张封面。render 从已校验母版取画，独立生成画面流、合成声音，复用未变轨道并封装。可单独用 covers、picture、audio。图样检查是结构预检，实际构图和语义需要看图。
- verify 检查完整解码、字幕、音画长度、配乐峰值、母版与原片的时间关系、轨道复制与封面尺寸。结果在对应 verify 目录的 report.json、sync.json、observations.jpg。技术缓存命中只说明同一结果已核查。真人听校、内容、发布状态由相应证据另记。
- 各阶段进入以指纹命名的子目录。sample 下 film.mp4 和 film.srt 应成对交付，jackets 下三张 cover-N.png 另交。冲突时查明差异，必要时换工作目录。保全旧版及原始素材。配乐、字幕、封面等单层修改遵守[复用说明](editing.md)。
- 单独验证人际表现可用 `node "$SK/scripts/reel.cjs" plan 关系演示`，再将 plan 换为 render。先遮字播放动作，再显示结论。若字体放在其它位置，设置 XT_FONT_DIR 指向含相同三种字体文件的目录。该短片不用项目真人、声音和时间线，不替代真实单元的验收。
- 工具不能决定讲者的真实意图，不能自动背书星象断言，也没有自动发布步骤。检查过的示意日期只属于对应原片。按[验收表](quality.md)复看当期结果。
