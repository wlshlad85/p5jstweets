using UnityEngine;

public class BoardBuilder : MonoBehaviour
{
    [Header("Grid Configuration")]
    [SerializeField] private int rows = 3;
    [SerializeField] private int columns = 5;
    [SerializeField] private float spacing = 2.0f;
    
    [Header("Slot Prefab")]
    [SerializeField] private GameObject slotPrefab;
    
    [Header("Board Parent")]
    [SerializeField] private Transform gameBoardParent;
    
    private GameObject[,] slots;
    
    void Start()
    {
        if (gameBoardParent == null)
        {
            GameObject gameBoard = GameObject.Find("GameBoard");
            if (gameBoard == null)
            {
                gameBoard = new GameObject("GameBoard");
                gameBoard.transform.position = Vector3.zero;
            }
            gameBoardParent = gameBoard.transform;
        }
        
        BuildBoard();
    }
    
    public void BuildBoard()
    {
        // Ensure gameBoardParent is set
        if (gameBoardParent == null)
        {
            GameObject gameBoard = GameObject.Find("GameBoard");
            if (gameBoard == null)
            {
                gameBoard = new GameObject("GameBoard");
                gameBoard.transform.position = Vector3.zero;
            }
            gameBoardParent = gameBoard.transform;
        }
        
        ClearBoard();
        slots = new GameObject[rows, columns];
        
        for (int row = 0; row < rows; row++)
        {
            for (int col = 0; col < columns; col++)
            {
                CreateSlot(row, col);
            }
        }
        
        CenterBoard();
    }
    
    private void CreateSlot(int row, int col)
    {
        GameObject slot;
        
        if (slotPrefab != null)
        {
            slot = Instantiate(slotPrefab, gameBoardParent);
        }
        else
        {
            slot = CreateDefaultSlot();
        }
        
        slot.name = $"{row} {col}";
        
        float xPos = col * spacing;
        float yPos = row * spacing;
        slot.transform.localPosition = new Vector3(xPos, yPos, 0);
        
        slots[row, col] = slot;
    }
    
    private GameObject CreateDefaultSlot()
    {
        GameObject slot = GameObject.CreatePrimitive(PrimitiveType.Quad);
        slot.transform.parent = gameBoardParent;
        
        MeshRenderer meshRenderer = slot.GetComponent<MeshRenderer>();
        if (meshRenderer != null && meshRenderer.sharedMaterial != null)
        {
            meshRenderer.sharedMaterial.color = new Color(0.5f, 0.5f, 0.5f, 1.0f);
        }
        
        slot.transform.localScale = new Vector3(1.5f, 1.5f, 1.0f);
        
        return slot;
    }
    
    private void CenterBoard()
    {
        float boardWidth = (columns - 1) * spacing;
        float boardHeight = (rows - 1) * spacing;
        
        float offsetX = -boardWidth / 2.0f;
        float offsetY = -boardHeight / 2.0f;
        
        gameBoardParent.position = new Vector3(offsetX, offsetY, 0);
    }
    
    private void ClearBoard()
    {
        if (slots != null)
        {
            foreach (GameObject slot in slots)
            {
                if (slot != null)
                {
                    DestroyImmediate(slot);
                }
            }
        }
        
        if (gameBoardParent != null)
        {
            while (gameBoardParent.childCount > 0)
            {
                DestroyImmediate(gameBoardParent.GetChild(0).gameObject);
            }
        }
    }
    
    public GameObject GetSlot(int row, int col)
    {
        if (row >= 0 && row < rows && col >= 0 && col < columns)
        {
            return slots[row, col];
        }
        return null;
    }
    
    public Vector2Int GetGridSize()
    {
        return new Vector2Int(columns, rows);
    }
    
    #if UNITY_EDITOR
    [ContextMenu("Rebuild Board")]
    public void RebuildBoard()
    {
        if (gameBoardParent == null)
        {
            GameObject gameBoard = GameObject.Find("GameBoard");
            if (gameBoard == null)
            {
                gameBoard = new GameObject("GameBoard");
            }
            gameBoardParent = gameBoard.transform;
        }
        BuildBoard();
    }
    #endif
}