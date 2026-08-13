# Pull Magnet Skills｜抽拉冰箱贴 Skills

把一张照片制作成“闭合线稿 → 向右抽拉 → 原始彩色照片出现”的抽拉冰箱贴状态图与 MP4 视频。

| Skill | 外壳策略 | 适合场景 |
| --- | --- | --- |
| `pull-magnet-precise` | 固定中性壳 | 强调尺寸、对应关系与机械稳定性 |
| `pull-magnet-creative` | 根据照片属性设计创意壳 | 强调纪念品感、个性与分享欲 |

两版共同遵守：彩色抽拉片必须使用锁定后的原始照片像素，不允许 AI 重绘照片中的文字；抽拉片不得越出外壳窗口；抽拉把手必须与主画面严密相连。

## 输出

- 闭合、中段、完全抽出状态 PNG
- H.264 MP4 动画
- 机械结构与源照片一致性验证结果

## 依赖

- Python 3.10+
- Pillow
- FFmpeg 与 ffprobe
- 创意版还需要宿主 Agent 具备图像生成或编辑能力；不可用时使用确定性回退方案

```bash
python -m pip install Pillow
ffmpeg -version
ffprobe -version
```

## 安装

### Codex CLI

把所需目录复制到：

```text
~/.agents/skills/pull-magnet-precise/
~/.agents/skills/pull-magnet-creative/
```

项目级安装可放入 `.agents/skills/`。

### Claude Code

```text
~/.claude/skills/pull-magnet-precise/
~/.claude/skills/pull-magnet-creative/
```

项目级安装可放入 `.claude/skills/`。

### Trae

放入项目 `.trae/skills/`，或把单个 Skill 目录压缩成 ZIP 后从 Skills 界面导入。部分版本也可启用 `.agents/skills/` 兼容目录。

## 使用示例

```text
使用 pull-magnet-precise，把这张照片制作成右向抽拉冰箱贴视频，输出闭合、中段、完全抽出三个状态图和 MP4。
```

```text
使用 pull-magnet-creative，把这张照片制作成右向抽拉冰箱贴视频。外壳根据照片的色彩、主题和情绪设计，直接输出三个状态图和 MP4。
```

## 选择建议

先用精准版验证照片比例、抽拉方向、窗口尺寸和视频节奏；需要照片专属收藏感时再使用创意版。创意壳提取色彩、材料感、节奏和少量抽象母题，不应直接复制照片里的建筑或主体作为外框。

## 许可与版权

代码、Skill 指令和仓库自有素材采用 [MIT License](LICENSE)，允许使用、修改和再发布，但必须保留版权和许可声明。

MIT 许可不覆盖用户照片、视频、肖像、个人信息、商标、角色、建筑作品、字体和其他第三方权利。使用者必须确保有权处理输入素材，并负责审核生成结果。详见 [NOTICE](NOTICE.md)。

本项目按“现状”提供，不保证适用于特定商业或知识产权场景。

