# Unity Setup Guide - Slot Machine Part 1

## Complete Step-by-Step Unity Implementation

This guide provides detailed instructions for manually implementing all FR1-FR8 requirements in Unity Editor.

---

## Prerequisites

1. **Install Unity Hub** from https://unity.com/download
2. **Install Unity 2021 LTS or later** through Unity Hub
3. **Create a Unity account** if you don't have one

---

## Part A: Project Creation (FR1)

### 1. Create New 2D Project
1. Open Unity Hub
2. Click the **"New project"** button
3. Select **"2D (Core)"** template
4. Configure:
   - Project name: `SlotMachine`
   - Location: Choose your preferred folder
   - Unity version: 2021.3 LTS or later
5. Click **"Create project"**
6. Wait for Unity to open

### 2. Verify 2D Setup
1. In Unity, check the top toolbar
2. Verify it shows **"2D"** mode (not 3D)
3. In Hierarchy, select **Main Camera**
4. In Inspector, verify:
   - Projection: **Orthographic** ✓
   - Clear Flags: **Solid Color**

**✅ FR1 Complete**: Unity 2D template with orthographic camera

---

## Part B: Camera Configuration (FR8)

### 1. Set Black Background
1. Select **Main Camera** in Hierarchy
2. In Inspector, find **Camera** component
3. Click the **Background** color field
4. Set color to:
   - R: 0
   - G: 0
   - B: 0
   - A: 255
5. Click outside to apply

### 2. Verify in Game View
1. Click the **Game** tab (next to Scene tab)
2. Confirm background appears **completely black**
3. If not black, return to step 1

**✅ FR8 Complete**: Camera background is black

---

## Part C: GameBoard Creation (FR2)

### 1. Create Empty Parent
1. Right-click in **Hierarchy** panel
2. Select **Create Empty**
3. Rename from "GameObject" to **"GameBoard"**
4. Select GameBoard in Hierarchy
5. In Inspector, verify Transform:
   - Position: (0, 0, 0)
   - Rotation: (0, 0, 0)
   - Scale: (1, 1, 1)

**✅ FR2 Complete**: GameBoard exists at scene root

---

## Part D: Create First Slot (FR4)

### 1. Create Square Sprite
1. Right-click in Hierarchy
2. Navigate to **2D Object → Sprites → Square**
3. A white square appears in the scene

### 2. Configure Slot Appearance
1. Select the Square in Hierarchy
2. Rename to **"0 0"** (zero space zero)
3. In Inspector, find **Sprite Renderer** component
4. Click **Color** field
5. Set to gray:
   - R: 128
   - G: 128
   - B: 128
   - A: 255

### 3. Set Slot Scale
1. Still in Inspector, find **Transform** component
2. Set Scale:
   - X: **1.5**
   - Y: **1.5**
   - Z: 1

### 4. Parent to GameBoard
1. Drag **"0 0"** onto **GameBoard** in Hierarchy
2. It should now be indented under GameBoard

**✅ FR4 Partial**: First gray square slot created

---

## Part E: Create 5×3 Grid (FR3, FR5, FR6)

### Method 1: Manual Duplication

#### Create Row 0 (Bottom Row)
1. Select slot **"0 0"** in Hierarchy
2. Press **Ctrl+D** (or Cmd+D on Mac) to duplicate
3. Rename to **"0 1"**
4. Set Position: (2, 0, 0)
5. Repeat for remaining slots in row 0:
   - **"0 2"** at position (4, 0, 0)
   - **"0 3"** at position (6, 0, 0)
   - **"0 4"** at position (8, 0, 0)

#### Create Row 1 (Middle Row)
1. Select **"0 0"**, duplicate (Ctrl+D)
2. Rename to **"1 0"**
3. Set Position: (0, 2, 0)
4. Create remaining row 1 slots:
   - **"1 1"** at position (2, 2, 0)
   - **"1 2"** at position (4, 2, 0)
   - **"1 3"** at position (6, 2, 0)
   - **"1 4"** at position (8, 2, 0)

#### Create Row 2 (Top Row)
1. Select **"0 0"**, duplicate (Ctrl+D)
2. Rename to **"2 0"**
3. Set Position: (0, 4, 0)
4. Create remaining row 2 slots:
   - **"2 1"** at position (2, 4, 0)
   - **"2 2"** at position (4, 4, 0)
   - **"2 3"** at position (6, 4, 0)
   - **"2 4"** at position (8, 4, 0)

### Method 2: Using BoardBuilder Script

1. Copy **BoardBuilder.cs** to `Assets/Scripts/`
2. Create empty GameObject named "BoardBuilder"
3. Add BoardBuilder script component
4. Set:
   - Rows: 3
   - Columns: 5
   - Spacing: 2.0
5. Right-click component → "Rebuild Board"

### Verify Grid Layout
1. In Scene view, you should see 15 gray squares
2. Arranged as 3 rows × 5 columns
3. Each slot 2 units apart from neighbors

**✅ FR3 Complete**: 15 slot objects visible
**✅ FR4 Complete**: All slots are gray squares at scale 1.5
**✅ FR5 Complete**: Slots named "row col" with zero-indexing
**✅ FR6 Complete**: 2-unit spacing between slots

---

## Part F: Center the Board

### Adjust GameBoard Position
1. Select **GameBoard** in Hierarchy
2. Set Position to center the grid:
   - X: **-4** (centers horizontally)
   - Y: **-2** (centers vertically)
   - Z: 0

### Adjust Camera if Needed
1. Select **Main Camera**
2. Ensure Orthographic Size is **5**
3. Position should be (0, 0, -10)

---

## Part G: Create Icon Prefabs (FR7)

### 1. Create Blue Icon
1. Right-click in Hierarchy
2. Select **2D Object → Sprites → Circle**
3. Rename to **"Blue"**
4. In Inspector:
   - Position: (0, 0, 0)
   - Scale: (1.2, 1.2, 1)
5. In Sprite Renderer:
   - Color: Blue (R:0, G:0, B:255)

### 2. Create Prefab Folder
1. In Project panel, right-click **Assets**
2. Select **Create → Folder**
3. Name it **"Prefabs"**

### 3. Save Blue as Prefab
1. Drag **Blue** from Hierarchy to **Assets/Prefabs** folder
2. Blue becomes a prefab (turns blue in Hierarchy)
3. Delete Blue from Hierarchy (prefab is saved)

### 4. Create Remaining Icons
1. Drag Blue prefab back to Hierarchy
2. Duplicate (Ctrl+D)
3. Rename to **"Red"**
4. Change color to Red (R:255, G:0, B:0)
5. Drag to Prefabs folder
6. Repeat for:
   - **Green** (R:0, G:255, B:0)
   - **Yellow** (R:255, G:255, B:0)
7. Delete all icons from Hierarchy

### 5. Verify Prefabs
1. In Project panel, open **Assets/Prefabs**
2. You should see:
   - Blue.prefab
   - Red.prefab
   - Green.prefab
   - Yellow.prefab

**✅ FR7 Complete**: Four colored icon prefabs created

---

## Part H: Add Scripts

### 1. Create Scripts Folder
1. In Project panel, right-click **Assets**
2. Select **Create → Folder**
3. Name it **"Scripts"**

### 2. Add Script Files
1. Copy all .cs files to `Assets/Scripts/`:
   - BoardBuilder.cs
   - IconLibrary.cs
   - Slot.cs
   - GameManager.cs

### 3. Create GameManager Object
1. Right-click in Hierarchy
2. Select **Create Empty**
3. Rename to **"GameManager"**
4. Add GameManager script component
5. Configure references if needed

---

## Part I: Save the Scene

### 1. Create Scenes Folder
1. In Project panel, right-click **Assets**
2. Select **Create → Folder**
3. Name it **"Scenes"**

### 2. Save Current Scene
1. File → Save As...
2. Navigate to **Assets/Scenes**
3. Name it **"Main"**
4. Click Save

---

## Validation Checklist

Run through this checklist to ensure all requirements are met:

### Visual Inspection
- [ ] Game view shows black background
- [ ] 15 gray squares visible in 5×3 arrangement
- [ ] Squares appear evenly spaced
- [ ] GameBoard exists in Hierarchy at root level

### Detailed Verification
- [ ] Camera is orthographic
- [ ] Each slot is named correctly ("0 0" through "2 4")
- [ ] Slot spacing is exactly 2 units (check Transform positions)
- [ ] All slots have scale (1.5, 1.5, 1)
- [ ] Four prefabs exist in Assets/Prefabs
- [ ] No console errors when pressing Play

### Using GameManager Validation
1. Select GameManager in Hierarchy
2. Right-click the GameManager component
3. Select **"Validate All Requirements"**
4. Check Console for results
5. All tests should show **PASS**

---

## Troubleshooting

### Problem: Slots not visible
- Check camera position is (0, 0, -10)
- Verify camera orthographic size is 5
- Ensure slots are children of GameBoard

### Problem: Incorrect spacing
- Check each slot's Transform.position
- X values should be: 0, 2, 4, 6, 8
- Y values should be: 0, 2, 4

### Problem: Prefabs not working
- Ensure they're in Assets/Prefabs folder
- Check that original GameObjects were deleted from scene
- Verify .prefab extension in Project panel

### Problem: Scripts have errors
- Ensure Unity version is 2021.3 or later
- Check that all scripts are in Assets/Scripts
- Verify no missing references in Inspector

---

## Final Checklist

Before considering Part 1 complete:

✅ **FR1**: Unity 2D template with orthographic camera
✅ **FR2**: GameBoard parent at scene root
✅ **FR3**: Exactly 15 slot objects visible
✅ **FR4**: All slots are gray squares at scale 1.5
✅ **FR5**: Slots named "0 0" through "2 4"
✅ **FR6**: 2-unit spacing between slot centers
✅ **FR7**: Four colored icon prefabs exist
✅ **FR8**: Camera background is black

## Next Steps

With Part 1 complete, you're ready for Part 2 which will add:
- Spin mechanics
- Random icon generation
- Win detection
- Scoring system
- Visual effects

---

## Quick Reference

### Keyboard Shortcuts
- **Ctrl+D**: Duplicate selected object
- **Ctrl+S**: Save scene
- **F**: Focus on selected object
- **Ctrl+Z**: Undo
- **Ctrl+Shift+Z**: Redo

### Transform Values
- Slot Scale: (1.5, 1.5, 1)
- Icon Scale: (1.2, 1.2, 1)
- Slot Spacing: 2 units
- Grid Size: 5 columns × 3 rows

### Color Values
- Gray Slot: RGB(128, 128, 128)
- Black Background: RGB(0, 0, 0)
- Blue Icon: RGB(0, 0, 255)
- Red Icon: RGB(255, 0, 0)
- Green Icon: RGB(0, 255, 0)
- Yellow Icon: RGB(255, 255, 0)