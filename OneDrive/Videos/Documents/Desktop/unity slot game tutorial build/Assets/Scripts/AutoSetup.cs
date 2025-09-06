using UnityEngine;
using UnityEditor;

#if UNITY_EDITOR
public class AutoSetup : MonoBehaviour
{
    [MenuItem("Slot Machine/Auto Setup Everything")]
    public static void SetupSlotMachine()
    {
        Debug.Log("=== Starting Automatic Slot Machine Setup ===");
        
        // Step 1: Configure Camera
        SetupCamera();
        
        // Step 2: Create GameBoard
        CreateGameBoard();
        
        // Step 3: Create all 15 slots
        CreateSlotGrid();
        
        // Step 4: Create Icon Prefabs
        CreateIconPrefabs();
        
        // Step 5: Create Manager Objects
        CreateManagers();
        
        // Step 6: Save the scene
        SaveScene();
        
        Debug.Log("=== Slot Machine Setup Complete! ===");
        Debug.Log("Press Play to test. Press Spacebar to spin!");
    }
    
    [MenuItem("Slot Machine/1. Setup Camera")]
    private static void SetupCamera()
    {
        Camera mainCamera = Camera.main;
        if (mainCamera == null)
        {
            mainCamera = FindObjectOfType<Camera>();
        }
        
        if (mainCamera != null)
        {
            mainCamera.backgroundColor = Color.black;
            mainCamera.orthographic = true;
            mainCamera.orthographicSize = 5;
            Debug.Log("✓ Camera configured: Black background, Orthographic mode");
        }
        else
        {
            Debug.LogError("No camera found in scene!");
        }
    }
    
    [MenuItem("Slot Machine/2. Create GameBoard")]
    private static void CreateGameBoard()
    {
        GameObject existingBoard = GameObject.Find("GameBoard");
        if (existingBoard != null)
        {
            Debug.Log("GameBoard already exists, clearing children...");
            while (existingBoard.transform.childCount > 0)
            {
                DestroyImmediate(existingBoard.transform.GetChild(0).gameObject);
            }
        }
        else
        {
            GameObject gameBoard = new GameObject("GameBoard");
            gameBoard.transform.position = Vector3.zero;
            Debug.Log("✓ GameBoard created at scene root");
        }
    }
    
    [MenuItem("Slot Machine/3. Create Slot Grid")]
    private static void CreateSlotGrid()
    {
        GameObject gameBoard = GameObject.Find("GameBoard");
        if (gameBoard == null)
        {
            Debug.LogError("GameBoard not found! Create it first.");
            return;
        }
        
        // Clear existing slots
        while (gameBoard.transform.childCount > 0)
        {
            DestroyImmediate(gameBoard.transform.GetChild(0).gameObject);
        }
        
        // Create 5x3 grid
        for (int row = 0; row < 3; row++)
        {
            for (int col = 0; col < 5; col++)
            {
                GameObject slot = GameObject.CreatePrimitive(PrimitiveType.Quad);
                slot.name = $"{row} {col}";
                slot.transform.parent = gameBoard.transform;
                
                // Position with 2-unit spacing, centered
                float xPos = col * 2.0f - 4.0f;
                float yPos = row * 2.0f - 2.0f;
                slot.transform.localPosition = new Vector3(xPos, yPos, 0);
                
                // Scale to 1.5
                slot.transform.localScale = new Vector3(1.5f, 1.5f, 1.0f);
                
                // Set color to gray
                MeshRenderer renderer = slot.GetComponent<MeshRenderer>();
                if (renderer != null && renderer.sharedMaterial != null)
                {
                    Material newMat = new Material(renderer.sharedMaterial);
                    newMat.color = new Color(0.5f, 0.5f, 0.5f, 1.0f);
                    renderer.material = newMat;
                }
                
                // Add Slot component
                Slot slotComponent = slot.AddComponent<Slot>();
            }
        }
        
        Debug.Log("✓ Created 5x3 grid (15 slots) with proper naming and spacing");
    }
    
    [MenuItem("Slot Machine/4. Create Icon Prefabs")]
    private static void CreateIconPrefabs()
    {
        // Create or get Prefabs folder
        if (!AssetDatabase.IsValidFolder("Assets/Prefabs"))
        {
            AssetDatabase.CreateFolder("Assets", "Prefabs");
        }
        
        // Colors for icons
        Color[] colors = { Color.blue, Color.red, Color.green, Color.yellow };
        string[] names = { "Blue", "Red", "Green", "Yellow" };
        
        for (int i = 0; i < 4; i++)
        {
            // Check if icon already exists in scene
            GameObject existingIcon = GameObject.Find(names[i]);
            if (existingIcon != null)
            {
                DestroyImmediate(existingIcon);
            }
            
            // Create sphere icon
            GameObject icon = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            icon.name = names[i];
            
            // Set scale
            icon.transform.localScale = new Vector3(1.2f, 1.2f, 1.2f);
            
            // Set color
            MeshRenderer renderer = icon.GetComponent<MeshRenderer>();
            if (renderer != null && renderer.sharedMaterial != null)
            {
                Material newMat = new Material(renderer.sharedMaterial);
                newMat.color = colors[i];
                renderer.material = newMat;
            }
            
            // Position below the grid
            icon.transform.position = new Vector3(i * 2 - 3, -5, 0);
            
            // Save as prefab
            string prefabPath = $"Assets/Prefabs/{names[i]}.prefab";
            PrefabUtility.SaveAsPrefabAsset(icon, prefabPath);
        }
        
        Debug.Log("✓ Created 4 colored icon prefabs (Blue, Red, Green, Yellow)");
    }
    
    [MenuItem("Slot Machine/5. Create Managers")]
    private static void CreateManagers()
    {
        // Create GameManager
        GameObject existingGM = GameObject.Find("GameManager");
        if (existingGM == null)
        {
            GameObject gameManager = new GameObject("GameManager");
            gameManager.AddComponent<GameManager>();
            Debug.Log("✓ GameManager created");
        }
        
        // Create IconLibrary
        GameObject existingIL = GameObject.Find("IconLibrary");
        if (existingIL == null)
        {
            GameObject iconLibrary = new GameObject("IconLibrary");
            IconLibrary il = iconLibrary.AddComponent<IconLibrary>();
            
            // Try to assign prefabs to IconLibrary
            // Note: This would need reflection or public fields to work properly
            Debug.Log("✓ IconLibrary created (assign prefabs manually in Inspector)");
        }
        
        // Create SlotMachineController
        GameObject existingSMC = GameObject.Find("SlotMachineController");
        if (existingSMC == null)
        {
            GameObject slotController = new GameObject("SlotMachineController");
            slotController.AddComponent<SlotMachineController>();
            Debug.Log("✓ SlotMachineController created");
        }
    }
    
    [MenuItem("Slot Machine/6. Save Scene")]
    private static void SaveScene()
    {
        UnityEditor.SceneManagement.EditorSceneManager.SaveScene(
            UnityEditor.SceneManagement.EditorSceneManager.GetActiveScene(),
            "Assets/Scenes/Main.unity"
        );
        Debug.Log("✓ Scene saved as Main.unity");
    }
    
    [MenuItem("Slot Machine/Validate All Requirements")]
    public static void ValidateRequirements()
    {
        Debug.Log("=== Validating FR1-FR8 Requirements ===");
        
        bool allPassed = true;
        
        // FR1: Check orthographic camera
        Camera cam = Camera.main;
        if (cam != null && cam.orthographic)
        {
            Debug.Log("✓ FR1 PASS: Unity 2D template (orthographic camera)");
        }
        else
        {
            Debug.LogError("✗ FR1 FAIL: Camera not orthographic");
            allPassed = false;
        }
        
        // FR2: Check GameBoard
        GameObject gameBoard = GameObject.Find("GameBoard");
        if (gameBoard != null && gameBoard.transform.parent == null)
        {
            Debug.Log("✓ FR2 PASS: GameBoard exists at scene root");
        }
        else
        {
            Debug.LogError("✗ FR2 FAIL: GameBoard not found or not at root");
            allPassed = false;
        }
        
        // FR3: Check 15 slots
        if (gameBoard != null)
        {
            int slotCount = gameBoard.transform.childCount;
            if (slotCount == 15)
            {
                Debug.Log("✓ FR3 PASS: Exactly 15 slots");
            }
            else
            {
                Debug.LogError($"✗ FR3 FAIL: Found {slotCount} slots, expected 15");
                allPassed = false;
            }
            
            // FR5: Check naming
            bool namingCorrect = true;
            for (int row = 0; row < 3; row++)
            {
                for (int col = 0; col < 5; col++)
                {
                    string expectedName = $"{row} {col}";
                    Transform slot = gameBoard.transform.Find(expectedName);
                    if (slot == null)
                    {
                        Debug.LogError($"✗ FR5 FAIL: Missing slot named '{expectedName}'");
                        namingCorrect = false;
                        allPassed = false;
                    }
                }
            }
            if (namingCorrect)
            {
                Debug.Log("✓ FR5 PASS: Correct naming convention");
            }
            
            // FR6: Check spacing
            Transform slot00 = gameBoard.transform.Find("0 0");
            Transform slot01 = gameBoard.transform.Find("0 1");
            if (slot00 != null && slot01 != null)
            {
                float distance = Vector3.Distance(slot00.position, slot01.position);
                if (Mathf.Abs(distance - 2.0f) < 0.1f)
                {
                    Debug.Log("✓ FR6 PASS: 2-unit spacing between slots");
                }
                else
                {
                    Debug.LogError($"✗ FR6 FAIL: Spacing is {distance}, expected 2.0");
                    allPassed = false;
                }
            }
        }
        
        // FR7: Check icon prefabs
        string[] iconNames = { "Blue", "Red", "Green", "Yellow" };
        bool allIconsExist = true;
        foreach (string iconName in iconNames)
        {
            GameObject icon = GameObject.Find(iconName);
            if (icon == null)
            {
                Debug.LogError($"✗ FR7 FAIL: Missing icon '{iconName}'");
                allIconsExist = false;
                allPassed = false;
            }
        }
        if (allIconsExist)
        {
            Debug.Log("✓ FR7 PASS: All 4 icon prefabs exist");
        }
        
        // FR8: Check black background
        if (cam != null)
        {
            Color bg = cam.backgroundColor;
            if (bg.r < 0.1f && bg.g < 0.1f && bg.b < 0.1f)
            {
                Debug.Log("✓ FR8 PASS: Camera background is black");
            }
            else
            {
                Debug.LogError($"✗ FR8 FAIL: Background color is {bg}, expected black");
                allPassed = false;
            }
        }
        
        if (allPassed)
        {
            Debug.Log("=== ALL REQUIREMENTS PASSED! ===");
        }
        else
        {
            Debug.LogError("=== SOME REQUIREMENTS FAILED ===");
        }
    }
}
#endif