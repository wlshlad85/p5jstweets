using UnityEngine;
using System.Collections;

public class GameManager : MonoBehaviour
{
    [Header("Components")]
    [SerializeField] private BoardBuilder boardBuilder;
    [SerializeField] private IconLibrary iconLibrary;
    
    [Header("Camera Settings")]
    [SerializeField] private Camera mainCamera;
    [SerializeField] private Color cameraBackgroundColor = Color.black;
    
    [Header("Grid Configuration")]
    [SerializeField] private int gridRows = 3;
    [SerializeField] private int gridColumns = 5;
    [SerializeField] private float slotSpacing = 2.0f;
    
    [Header("Debug Settings")]
    [SerializeField] private bool autoPopulateOnStart = false;
    [SerializeField] private bool showDebugInfo = false;
    
    private static GameManager instance;
    
    public static GameManager Instance
    {
        get
        {
            if (instance == null)
            {
                instance = FindObjectOfType<GameManager>();
                if (instance == null)
                {
                    GameObject managerObject = new GameObject("GameManager");
                    instance = managerObject.AddComponent<GameManager>();
                }
            }
            return instance;
        }
    }
    
    void Awake()
    {
        if (instance != null && instance != this)
        {
            Destroy(gameObject);
            return;
        }
        
        instance = this;
        DontDestroyOnLoad(gameObject);
        
        InitializeComponents();
    }
    
    void Start()
    {
        SetupCamera();
        SetupBoard();
        
        if (autoPopulateOnStart)
        {
            StartCoroutine(PopulateBoardWithIcons());
        }
        
        ValidateSetup();
    }
    
    private void InitializeComponents()
    {
        if (boardBuilder == null)
        {
            boardBuilder = FindObjectOfType<BoardBuilder>();
            if (boardBuilder == null)
            {
                GameObject builderObject = new GameObject("BoardBuilder");
                boardBuilder = builderObject.AddComponent<BoardBuilder>();
            }
        }
        
        if (iconLibrary == null)
        {
            iconLibrary = FindObjectOfType<IconLibrary>();
            if (iconLibrary == null)
            {
                GameObject libraryObject = new GameObject("IconLibrary");
                iconLibrary = libraryObject.AddComponent<IconLibrary>();
            }
        }
        
        if (mainCamera == null)
        {
            mainCamera = Camera.main;
            if (mainCamera == null)
            {
                mainCamera = FindObjectOfType<Camera>();
            }
        }
    }
    
    private void SetupCamera()
    {
        if (mainCamera != null)
        {
            mainCamera.backgroundColor = cameraBackgroundColor;
            mainCamera.orthographic = true;
            mainCamera.orthographicSize = 5;
            
            if (showDebugInfo)
            {
                Debug.Log($"Camera setup complete: Background color set to {cameraBackgroundColor}");
            }
        }
        else
        {
            Debug.LogError("Main Camera not found! Please ensure a camera exists in the scene.");
        }
    }
    
    private void SetupBoard()
    {
        GameObject gameBoard = GameObject.Find("GameBoard");
        if (gameBoard == null)
        {
            gameBoard = new GameObject("GameBoard");
            gameBoard.transform.position = Vector3.zero;
            
            if (showDebugInfo)
            {
                Debug.Log("GameBoard parent created at scene root");
            }
        }
        
        if (boardBuilder != null)
        {
            boardBuilder.BuildBoard();
            
            if (showDebugInfo)
            {
                Debug.Log($"Board built with {gridRows} rows and {gridColumns} columns");
            }
        }
    }
    
    private IEnumerator PopulateBoardWithIcons()
    {
        yield return new WaitForSeconds(0.5f);
        
        Slot[] slots = FindObjectsOfType<Slot>();
        
        foreach (Slot slot in slots)
        {
            if (Random.Range(0f, 1f) > 0.3f)
            {
                IconType randomType = (IconType)Random.Range(0, 4);
                slot.SetIconFromLibrary(randomType);
                yield return new WaitForSeconds(0.05f);
            }
        }
        
        if (showDebugInfo)
        {
            Debug.Log("Board populated with random icons");
        }
    }
    
    private void ValidateSetup()
    {
        bool allTestsPassed = true;
        
        if (!ValidateFR1_Unity2DTemplate())
        {
            allTestsPassed = false;
            Debug.LogWarning("FR1 Failed: Unity 2D template not properly configured");
        }
        
        if (!ValidateFR2_GameBoardExists())
        {
            allTestsPassed = false;
            Debug.LogWarning("FR2 Failed: GameBoard parent not found at scene root");
        }
        
        if (!ValidateFR3_SlotCount())
        {
            allTestsPassed = false;
            Debug.LogWarning("FR3 Failed: Expected 15 slots, found different count");
        }
        
        if (!ValidateFR8_CameraBackground())
        {
            allTestsPassed = false;
            Debug.LogWarning("FR8 Failed: Camera background is not black");
        }
        
        if (allTestsPassed && showDebugInfo)
        {
            Debug.Log("All validation tests passed successfully!");
        }
    }
    
    private bool ValidateFR1_Unity2DTemplate()
    {
        return mainCamera != null && mainCamera.orthographic;
    }
    
    private bool ValidateFR2_GameBoardExists()
    {
        GameObject gameBoard = GameObject.Find("GameBoard");
        return gameBoard != null && gameBoard.transform.parent == null;
    }
    
    private bool ValidateFR3_SlotCount()
    {
        GameObject gameBoard = GameObject.Find("GameBoard");
        if (gameBoard != null)
        {
            int slotCount = 0;
            foreach (Transform child in gameBoard.transform)
            {
                if (child.name.Contains(" "))
                {
                    slotCount++;
                }
            }
            return slotCount == 15;
        }
        return false;
    }
    
    private bool ValidateFR8_CameraBackground()
    {
        if (mainCamera != null)
        {
            Color bgColor = mainCamera.backgroundColor;
            return bgColor.r < 0.1f && bgColor.g < 0.1f && bgColor.b < 0.1f;
        }
        return false;
    }
    
    public BoardBuilder GetBoardBuilder()
    {
        return boardBuilder;
    }
    
    public IconLibrary GetIconLibrary()
    {
        return iconLibrary;
    }
    
    #if UNITY_EDITOR
    [ContextMenu("Validate All Requirements")]
    public void ValidateAllRequirements()
    {
        Debug.Log("=== Validating FR1-FR8 Requirements ===");
        
        Debug.Log($"FR1 (2D Template): {(ValidateFR1_Unity2DTemplate() ? "PASS" : "FAIL")}");
        Debug.Log($"FR2 (GameBoard): {(ValidateFR2_GameBoardExists() ? "PASS" : "FAIL")}");
        Debug.Log($"FR3 (15 Slots): {(ValidateFR3_SlotCount() ? "PASS" : "FAIL")}");
        
        GameObject gameBoard = GameObject.Find("GameBoard");
        if (gameBoard != null)
        {
            bool namingCorrect = true;
            bool spacingCorrect = true;
            
            for (int row = 0; row < 3; row++)
            {
                for (int col = 0; col < 5; col++)
                {
                    string expectedName = $"{row} {col}";
                    Transform slot = gameBoard.transform.Find(expectedName);
                    
                    if (slot == null)
                    {
                        namingCorrect = false;
                        Debug.LogWarning($"FR5: Missing slot with name '{expectedName}'");
                    }
                    else if (col > 0)
                    {
                        Transform prevSlot = gameBoard.transform.Find($"{row} {col - 1}");
                        if (prevSlot != null)
                        {
                            float distance = Vector3.Distance(slot.position, prevSlot.position);
                            if (Mathf.Abs(distance - 2.0f) > 0.1f)
                            {
                                spacingCorrect = false;
                                Debug.LogWarning($"FR6: Incorrect spacing between slots {prevSlot.name} and {slot.name}: {distance}");
                            }
                        }
                    }
                }
            }
            
            Debug.Log($"FR5 (Naming): {(namingCorrect ? "PASS" : "FAIL")}");
            Debug.Log($"FR6 (Spacing): {(spacingCorrect ? "PASS" : "FAIL")}");
        }
        
        bool prefabsExist = CheckPrefabsExist();
        Debug.Log($"FR7 (Prefabs): {(prefabsExist ? "PASS" : "FAIL")}");
        
        Debug.Log($"FR8 (Black Background): {(ValidateFR8_CameraBackground() ? "PASS" : "FAIL")}");
        
        Debug.Log("=== Validation Complete ===");
    }
    
    private bool CheckPrefabsExist()
    {
        string[] prefabNames = { "Blue", "Red", "Green", "Yellow" };
        foreach (string prefabName in prefabNames)
        {
            GameObject prefab = GameObject.Find(prefabName);
            if (prefab == null)
            {
                Debug.LogWarning($"FR7: Missing icon GameObject '{prefabName}'");
                return false;
            }
        }
        return true;
    }
    
    [ContextMenu("Populate Test Icons")]
    public void PopulateTestIcons()
    {
        StartCoroutine(PopulateBoardWithIcons());
    }
    #endif
}