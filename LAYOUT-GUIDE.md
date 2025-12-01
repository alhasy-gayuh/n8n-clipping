# 🎬 Reaction Video Layout Guide

## 📐 Layout Ratio: 65:35

```
┌─────────────────────────────┐
│                             │
│      MAIN CONTENT (TOP)     │  ◄─── 65% (1248px)
│      Primary video/audio    │
│                             │
│                             │
├─────────────────────────────┤ ◄─── Subtitle position (centered)
│                             │
│   REACTION VIDEO (BOTTOM)   │  ◄─── 35% (672px)
│   Gameplay/B-roll/Face cam  │
│                             │
└─────────────────────────────┘

Total Height: 1920px (9:16 vertical)
Width: 1080px
```

## 🎯 Key Measurements

| Component               | Height | Percentage | Notes                      |
| ----------------------- | ------ | ---------- | -------------------------- |
| Top Panel (Main)        | 1248px | 65%        | Primary content with audio |
| Bottom Panel (Reaction) | 672px  | 35%        | Secondary video, looped    |
| Total                   | 1920px | 100%       | Standard vertical video    |
| Width                   | 1080px | -          | Standard mobile width      |

## 📍 Caption Position

- **Alignment**: Center (horizontally)
- **Vertical Position**: Between top and bottom panels (~960px from top)
- **Margin**: 500px from bottom
- **Font Size**: 64px
- **Max Words**: 3 words per caption group
- **Animation**: Pop-in effect (scale 100% → 110% → 100%)

## 🎨 Visual Layout

```
0px    ┬───────────────────────┬
       │                       │
       │                       │
       │                       │
       │    Main Content       │
       │    (Podcast/Video)    │
       │                       │
       │                       │
1248px ├───────────────────────┤ ◄─── Split line (65% mark)
       │                       │
       │  ╔═══════════════╗    │
       │  ║   SUBTITLE    ║    │ ◄─── Caption overlay
       │  ╚═══════════════╝    │
       │                       │
       │  Reaction/Gameplay    │
       │                       │
1920px ┴───────────────────────┴
```

## 🔧 Configuration Values

```python
# Current Config
OUTPUT_WIDTH = 1080
OUTPUT_HEIGHT = 1920
TOP_HEIGHT = 1248      # 65% - Main content
BOTTOM_HEIGHT = 672    # 35% - Reaction

# Caption Settings
CAPTION_MARGIN_V = 500  # Distance from bottom
CAPTION_ALIGNMENT = 5   # Center alignment
FONT_SIZE = 64          # Large readable text
```

## 🎬 Example Use Cases

### 1. Podcast + Gameplay

```
┌─────────────────────┐
│  Podcast Interview  │ 65% - Audio + talking heads
├─────────────────────┤
│  Minecraft Gameplay │ 35% - Looped gameplay B-roll
└─────────────────────┘
```

### 2. Tutorial + Face Cam

```
┌─────────────────────┐
│  Screen Recording   │ 65% - Main tutorial content
├─────────────────────┤
│  Presenter Face Cam │ 35% - Reaction/commentary
└─────────────────────┘
```

### 3. Story Time + Animation

```
┌─────────────────────┐
│  Storyteller Video  │ 65% - Main narrative
├─────────────────────┤
│  Animated Scenes    │ 35% - Visual storytelling
└─────────────────────┘
```

## 🐛 Subtitle Sync Fixes Applied

### Issue: Subtitles not syncing correctly

**Root Causes:**

1. Negative timestamps when segments start before clip
2. No validation of timing ranges
3. Relative path issues with ASS files
4. Missing timestamp preservation in FFmpeg

**Fixes:**

1. ✅ Validate segment timing against clip boundaries
2. ✅ Skip segments outside clip range
3. ✅ Ensure minimum duration for each caption
4. ✅ Use absolute paths for subtitle files
5. ✅ Add `-copyts` flag to preserve timestamps
6. ✅ Better error handling for empty/invalid segments

### Testing Subtitle Sync

```bash
# Test with a specific clip
docker exec clipper python3 /app/reaction_pipeline.py \
  test_main.mp4 test_bottom.mp4

# Check subtitle file
cat clips/clip_01.ass

# Look for:
# - No negative timestamps
# - Sequential timing
# - No overlapping captions
```

## 📊 Comparison: Old vs New

| Aspect        | Old (50:50) | New (65:35)           |
| ------------- | ----------- | --------------------- |
| Top height    | 960px       | 1248px                |
| Bottom height | 960px       | 672px                 |
| Main focus    | Equal       | Main content dominant |
| Best for      | Dual focus  | Story + context       |
| Subtitle sync | ❌ Issues   | ✅ Fixed              |

## 🎯 Best Practices

1. **Main Video (Top 65%)**

   - Should be the primary content people came to watch
   - Contains the main audio track
   - Can be podcast, tutorial, story, etc.

2. **Bottom Video (35%)**

   - Supporting content
   - Can be looped/repeated
   - Examples: gameplay, B-roll, face cam, animations
   - Should complement, not compete

3. **Captions**
   - Position at the junction (between videos)
   - High contrast for readability
   - Short phrases (3 words max)
   - Animated for engagement

## 🔄 How It Works

```
Main Video (65%) ──┐
                    ├──> Stack Vertically ──> Add Captions ──> Final Output
Bottom Video (35%) ─┘
```

Process:

1. Cut main video segment (with timestamps)
2. Prepare bottom video (loop if needed)
3. Scale both to correct heights
4. Stack vertically with effects
5. Generate synced subtitles
6. Burn subtitles to final video

## 💡 Tips

- Use **high-quality main video** for top panel
- **Bottom video can be lower quality** (smaller space)
- Test subtitle sync on **various clip lengths**
- Adjust `CAPTION_MARGIN_V` if text overlaps bottom video
- Use `--force` flag to re-render with new settings

---

**Note**: After changing Config values, restart the container:

```bash
docker-compose restart clipper
```
