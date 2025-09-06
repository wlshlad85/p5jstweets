# Unity Slot Machine Game - Part 1

A 2D slot machine game tutorial implementation in Unity, featuring a 5×3 grid layout with colored icon prefabs.

## Overview

This project implements Part 1 of a Unity slot machine tutorial, focusing on the foundational visual layout and asset creation. The deliverable includes a properly configured 5×3 grid of gray slot squares and four colored circle icon prefabs (Blue, Red, Green, Yellow).

## Features

- **5×3 Slot Grid**: 15 slots arranged in 5 columns and 3 rows
- **Deterministic Layout**: Consistent 2-unit spacing between slots
- **Icon Prefab System**: Four colored circle prefabs ready for instantiation
- **Modular Architecture**: Separated concerns with BoardBuilder, IconLibrary, and Slot components
- **Validation System**: Built-in FR1-FR8 requirement validation

## Requirements

- Unity 2021 LTS or later (2022.x recommended)
- Unity 2D template
- Windows, macOS, or Linux development environment

## Project Structure

```
unity-slot-game-tutorial-build/
├── Assets/
│   ├── Scenes/
│   │   └── Main.unity              # Main game scene
│   ├── Prefabs/
│   │   ├── Slot.prefab            # Gray square slot prefab
│   │   ├── Blue.prefab            # Blue circle icon
│   │   ├── Red.prefab             # Red circle icon
│   │   ├── Green.prefab           # Green circle icon
│   │   └── Yellow.prefab          # Yellow circle icon
│   └── Scripts/
│       ├── BoardBuilder.cs        # Grid generation logic
│       ├── IconLibrary.cs         # Icon management system
│       ├── Slot.cs               # Individual slot behavior
│       └── GameManager.cs        # Game coordination
├── docs/
│   ├── prd.md                    # Product requirements document
│   └── screenshot_grid.png       # Visual documentation
└── README.md                      # This file
```

## Setup Instructions

### Step 1: Create Unity Project

1. Open Unity Hub
2. Click "New Project"
3. Select "2D (Core)" template
4. Name the project "SlotMachine"
5. Choose your project location
6. Click "Create project"

### Step 2: Configure Camera

1. Select Main Camera in the Hierarchy
2. In the Inspector, set:
   - Background: Black (RGB: 0, 0, 0)
   - Projection: Orthographic
   - Size: 5
3. Verify black background in Game view

### Step 3: Create GameBoard Parent

1. Right-click in Hierarchy
2. Select "Create Empty"
3. Rename to "GameBoard"
4. Set Transform Position to (0, 0, 0)

### Step 4: Create Slot Template

1. Right-click in Hierarchy
2. Select "2D Object" → "Sprites" → "Square"
3. In the Inspector:
   - Set Sprite Renderer Color to Gray (RGB: 128, 128, 128)
   - Set Transform Scale to (1.5, 1.5, 1)
4. Rename to "0 0"
5. Drag under GameBoard parent

### Step 5: Generate 5×3 Grid

Using the BoardBuilder script:
1. Create an empty GameObject named "BoardBuilder"
2. Add the BoardBuilder.cs script component
3. Configure:
   - Rows: 3
   - Columns: 5
   - Spacing: 2.0
4. Click "Rebuild Board" in the context menu

OR manually:
1. Duplicate the slot (Ctrl+D) 14 times
2. Position each slot with 2-unit spacing:
   - Row 0: (0,0), (2,0), (4,0), (6,0), (8,0)
   - Row 1: (0,2), (2,2), (4,2), (6,2), (8,2)
   - Row 2: (0,4), (2,4), (4,4), (6,4), (8,4)
3. Name each slot "row col" (e.g., "0 0", "0 1", ... "2 4")

### Step 6: Create Icon Prefabs

1. Create Blue Icon:
   - Right-click in Hierarchy
   - Select "2D Object" → "Sprites" → "Circle"
   - Name it "Blue"
   - Set Position to (0, 0, 0)
   - Set Scale to (1.2, 1.2, 1)
   - Set Sprite Renderer Color to Blue
   - Drag to Assets/Prefabs folder

2. Create other icons:
   - Duplicate Blue (Ctrl+D)
   - Rename to "Red", set color to Red
   - Duplicate again for "Green" (color: Green)
   - Duplicate again for "Yellow" (color: Yellow)
   - Save all as prefabs in Assets/Prefabs

### Step 7: Add Scripts

1. Copy all .cs files to Assets/Scripts/
2. Create GameManager:
   - Create empty GameObject named "GameManager"
   - Add GameManager.cs component
   - Configure references in Inspector

### Step 8: Validate Setup

1. In Unity, select GameManager
2. Right-click and choose "Validate All Requirements"
3. Check console for validation results
4. All FR1-FR8 tests should pass

## Functional Requirements Checklist

- [ ] **FR1**: Unity 2D template with orthographic camera
- [ ] **FR2**: GameBoard GameObject at scene root
- [ ] **FR3**: Exactly 15 slot objects (5×3 grid)
- [ ] **FR4**: Gray Square sprites at scale ~1.5
- [ ] **FR5**: Slots named "0 0" through "2 4" (zero-indexed)
- [ ] **FR6**: 2-unit spacing between slot centers
- [ ] **FR7**: Four icon prefabs (Blue, Red, Green, Yellow)
- [ ] **FR8**: Camera background set to black

## Scripts Overview

### BoardBuilder.cs
- Generates the 5×3 grid programmatically
- Configurable rows, columns, and spacing
- Automatic centering of the board
- Editor context menu for rebuilding

### IconLibrary.cs
- Manages the four icon prefabs
- Singleton pattern for global access
- Methods for spawning icons by type
- Random icon generation support

### Slot.cs
- Individual slot behavior management
- Icon assignment and clearing
- Grid position tracking
- Visual highlighting support

### GameManager.cs
- Central game coordination
- Camera setup and validation
- FR1-FR8 requirement validation
- Debug and testing utilities

## Testing

Run the built-in validation:

```csharp
// From GameManager context menu:
"Validate All Requirements"

// Or via code:
GameManager.Instance.ValidateAllRequirements();
```

Expected output:
```
=== Validating FR1-FR8 Requirements ===
FR1 (2D Template): PASS
FR2 (GameBoard): PASS
FR3 (15 Slots): PASS
FR5 (Naming): PASS
FR6 (Spacing): PASS
FR7 (Prefabs): PASS
FR8 (Black Background): PASS
=== Validation Complete ===
```

## Common Issues & Solutions

### Issue: Slots not visible
**Solution**: Ensure camera is positioned at (0, 0, -10) and orthographic size is 5

### Issue: Incorrect spacing
**Solution**: Use BoardBuilder script with spacing = 2.0, or manually set positions as multiples of 2

### Issue: Prefabs not saving
**Solution**: After configuring GameObjects, drag them to Assets/Prefabs folder

### Issue: Black background not showing
**Solution**: Check Game view (not Scene view), ensure Camera background is set to black

## Next Steps (Part 2)

Future implementation will include:
- Spin mechanics and animations
- Win pattern detection
- Scoring system
- Sound effects and music
- Credits/economy system
- Save/load functionality

## License

This is a tutorial project for educational purposes.

## Contributors

- Unity Build Agent - Scene and prefab creation
- C# Gameplay Agent - Script implementation
- QA Agent - Validation and testing
- Documentation Agent - README and guides

## Support

For issues or questions:
1. Check the PRD document in `/docs/prd.md`
2. Review the build rules in `/build_rules.md`
3. Consult the tutorial guide in `/tutorial_claude.md`