# 从本期原片开始

先按[安装说明](../README.md)准备环境。示例为 macOS / Linux。所有脚本以技能目录为准。用绝对路径引用原片。切到项目根目录后，先检查目标单元是否已有结果。下面以新单元 DEMO 为例，实际改为本期 ID。原片只读，保留上一版。

```sh
SK="${CODEX_HOME:-$HOME/.codex}/skills/xingtu-video-clipping"
P="$SK/.venv/bin/python"
S="$SK/scripts"
SRC="$PWD/本期原片.mp4"
mkdir -p workspace/DEMO
cd workspace/DEMO
"$P" -B "$S/transcribe_video_source.py" --source "$SRC" --source-id DEMO --workspace . --plan
```

需要转写时去掉 --plan。保存原始识别，完整建立单元和排除表。依据[剪辑规则](editing.md)审查每个切点。下面是字段说明，不能直接用示例数字代替真实片段。

- content.json 顶层 units 数组。各行写 unit_id、topic、hook、closing、boundary。额外保存完整原话、起止秒、选择依据和上下文。没有人工批准时 content_pass 保持 false。
- edl.json 写 unit_id、source_sha256、expected_output_duration、edge_padding_ms、ranges。每个范围按原速写 source_start、source_end、output_start、output_end、quote。按原片帧率对齐，连续累加输出时间，单列逐切点检查。
- 用 [board.json](../examples/board.json) 作格式参考。修改 unit 和 paths，original 指向真实原片。所有路径相对本期 board.json。母版制作前仅需 paths 的 original、source_record、source_asr、edl、freeze 及可选 pace，后续填齐其他字段。变速见[字速策略](pace.md)。先生成拼接稿并复核，符合条件后才执行第二行冻结。

```sh
"$P" -B "$S/video_pipeline_edl_gate.py" --source-asr transcripts/source_word_level.json --content-units content.json --workspace .. DEMO
"$P" -B "$S/video_pipeline_edl_gate.py" --source-asr transcripts/source_word_level.json --content-units content.json --workspace .. DEMO --freeze --reviewer Codex --reviewer-kind agent
"$P" -B "$S/master.py" plan board.json --work paced
"$P" -B "$S/master.py" render board.json --work paced
for backend in whisper paraformer; do
  "$P" -B "$S/transcribe_clean_batch.py" --manifest paced/clean_asr_manifest.json --backend "$backend" --plan
done
```

确认待执行单元、缓存及模型，再将上面的双识别循环去掉 --plan 执行。按[校正与分波](kit.md)建立校正台账、短波和独立 SRT。必须核对母版哈希、两套识别、台账、字幕时间和正文。字幕识别分歧要听校，不能用文稿直接覆盖。

## 真人口播

按[口播字幕](../paradigms/subtitle-talk.md)转成 talk.json。使用秒和纯文本，强调采用 runs，所有 runs 拼接须与正文一致。例子如下。

```json
[{"start":0.08,"end":1.6,"text":"白羊座的伙伴们","runs":[{"text":"白羊座","color":"yellow"},{"text":"的伙伴们","color":"white"}]}]
```

```sh
CLEAN="paced/build/DEMO_clean.mp4"
"$P" -B "$S/render_subtitle_final.py" --clean "$CLEAN" --cues talk.json --output talk/film.mp4 --report talk/report.json --work-dir talk/layers --encoder libx264 --plan
"$P" -B "$S/talk_covers.py" plan --clean "$CLEAN" --spec covers.json --work talk/covers
```

先核对计划。字幕去掉 --plan 后生成同名 SRT 与 MP4，检查音轨包哈希。封面按[三个构图](../examples/talk-covers.json)准备 covers.json，frame 是从 0 开始的三个不同帧，第二张 giant 四字。可选 face 为源画面 x、y、宽、高，background 为相对配置文件的本期背景，brand 仅写已确认的署名。将 plan 换成 render，复核 covers.jpg、三张 1080×1440 和人脸裁切。

## 星象秘境

使用 [运行手册](kit.md) 的分镜、图样、封面、音乐、封装和 verify 命令。依赖已随技能安装。示例文件用于校验结构，影片帧数、分镜、台账、字幕和所有素材都须与本期相符。

## 星空舞台

[配置示例](../examples/stage.json)搭配示例字幕仅说明格式。自备 show.json，art 按该文件所在目录填写，缺图时用空字符串。face 用中心点 x、y 和正方形边长 d。每个章节以秒标记开始、回到真人和结束，进度标签一至两个字。真实讲者为陈安逸且经核实可沿用整张历史介绍时填 presenter 为 chen-anyi，首个圆窗须留足 6.1 秒。其他讲者留空，另行核实资料。历史贴片含机构和业绩文字，必须按本期确认。

```sh
CLEAN="paced/build/DEMO_clean.mp4"
"$P" -B "$S/stage.py" plan --show show.json --clean "$CLEAN" --cues cues.json --work stage
"$P" -B "$S/stage.py" init --show show.json --clean "$CLEAN" --cues cues.json --work stage
cd stage
npm ci --ignore-scripts --no-fund --no-audit
npm run check
npm run still -- --frame=30
```

init 在新目录复制本期母版、字体、素材、字幕和通用模板，写入 inputs.json、out/film.srt。第一次出图时 Remotion 需要获取浏览器。内含夜空、圆窗、完整 TeacherCard、分章进度、主题图、章末星笺和逐字字幕。按[舞台规范](../paradigms/astro-stage.md)在本期 src/Main.tsx 实现符合原话的演示动作，复核介绍、裁切和字幕。保留旧版，改了工程或字体就重新计算输入和输出指纹。先检查章节和转场样帧，再正式编码。默认输出静音画面，下面用纯人声封装。需要配乐时换成已按本期人声混好的音轨，核对响度和同步。

```sh
npm run render
ffmpeg -v error -n -i out/picture.mp4 -i public/talk_cut.mp4 -map 0:v:0 -map 1:a:0 -c copy -movflags +faststart out/film.mp4
ffmpeg -v error -xerror -i out/film.mp4 -f null -
```

用本期母版取独立封面。所有路线最后按[验收规范](quality.md)分别记录机器检查、人工听校、内容审核和发布状态。
