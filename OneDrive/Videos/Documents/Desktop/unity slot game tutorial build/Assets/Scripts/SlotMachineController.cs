using UnityEngine;
using System.Collections;
using System.Collections.Generic;

public class SlotMachineController : MonoBehaviour
{
    [Header("Game Settings")]
    [SerializeField] private float spinDuration = 2.0f;
    [SerializeField] private float spinSpeed = 10.0f;
    [SerializeField] private bool autoSpin = false;
    [SerializeField] private float autoSpinDelay = 3.0f;
    
    [Header("References")]
    [SerializeField] private BoardBuilder boardBuilder;
    [SerializeField] private IconLibrary iconLibrary;
    
    private bool isSpinning = false;
    private Slot[,] slotGrid;
    
    void Start()
    {
        InitializeReferences();
        PopulateInitialBoard();
        
        if (autoSpin)
        {
            StartCoroutine(AutoSpinRoutine());
        }
    }
    
    private void InitializeReferences()
    {
        if (boardBuilder == null)
        {
            boardBuilder = FindObjectOfType<BoardBuilder>();
        }
        
        if (iconLibrary == null)
        {
            iconLibrary = FindObjectOfType<IconLibrary>();
        }
        
        // Get all slots and organize them in a grid
        GameObject gameBoard = GameObject.Find("GameBoard");
        if (gameBoard != null)
        {
            slotGrid = new Slot[3, 5];
            Slot[] allSlots = gameBoard.GetComponentsInChildren<Slot>();
            
            foreach (Slot slot in allSlots)
            {
                int row = slot.GetRow();
                int col = slot.GetColumn();
                if (row >= 0 && row < 3 && col >= 0 && col < 5)
                {
                    slotGrid[row, col] = slot;
                }
            }
        }
    }
    
    private void PopulateInitialBoard()
    {
        if (slotGrid == null) return;
        
        for (int row = 0; row < 3; row++)
        {
            for (int col = 0; col < 5; col++)
            {
                if (slotGrid[row, col] != null)
                {
                    IconType randomType = (IconType)Random.Range(0, 4);
                    slotGrid[row, col].SetIconFromLibrary(randomType);
                }
            }
        }
    }
    
    public void Spin()
    {
        if (!isSpinning)
        {
            StartCoroutine(SpinRoutine());
        }
    }
    
    private IEnumerator SpinRoutine()
    {
        isSpinning = true;
        
        // Animate spin for each column
        for (int col = 0; col < 5; col++)
        {
            StartCoroutine(SpinColumn(col));
            yield return new WaitForSeconds(0.1f); // Stagger column spins
        }
        
        // Wait for spin duration
        yield return new WaitForSeconds(spinDuration);
        
        // Set final icons
        for (int col = 0; col < 5; col++)
        {
            for (int row = 0; row < 3; row++)
            {
                if (slotGrid[row, col] != null)
                {
                    IconType randomType = (IconType)Random.Range(0, 4);
                    slotGrid[row, col].SetIconFromLibrary(randomType);
                }
            }
        }
        
        // Check for wins
        CheckForWins();
        
        isSpinning = false;
    }
    
    private IEnumerator SpinColumn(int column)
    {
        float elapsedTime = 0;
        
        while (elapsedTime < spinDuration)
        {
            // Randomly change icons during spin
            for (int row = 0; row < 3; row++)
            {
                if (slotGrid[row, column] != null && Random.Range(0f, 1f) > 0.7f)
                {
                    IconType randomType = (IconType)Random.Range(0, 4);
                    slotGrid[row, column].SetIconFromLibrary(randomType);
                }
            }
            
            elapsedTime += 0.1f;
            yield return new WaitForSeconds(0.1f);
        }
    }
    
    private void CheckForWins()
    {
        // Check horizontal lines
        for (int row = 0; row < 3; row++)
        {
            if (CheckLine(row, 0, row, 1, row, 2, row, 3, row, 4))
            {
                Debug.Log($"Win on row {row}!");
                HighlightWinningLine(row, 0, row, 1, row, 2, row, 3, row, 4);
            }
        }
        
        // Add more win patterns here (diagonals, shapes, etc.)
    }
    
    private bool CheckLine(params int[] positions)
    {
        if (positions.Length % 2 != 0) return false;
        
        List<IconType> icons = new List<IconType>();
        
        for (int i = 0; i < positions.Length; i += 2)
        {
            int row = positions[i];
            int col = positions[i + 1];
            
            if (slotGrid[row, col] != null && slotGrid[row, col].HasIcon())
            {
                // This is simplified - you'd need to track icon types properly
                icons.Add(IconType.Blue); // Placeholder
            }
        }
        
        // Check if all icons match (simplified)
        if (icons.Count == 5)
        {
            IconType first = icons[0];
            foreach (IconType icon in icons)
            {
                if (icon != first) return false;
            }
            return true;
        }
        
        return false;
    }
    
    private void HighlightWinningLine(params int[] positions)
    {
        for (int i = 0; i < positions.Length; i += 2)
        {
            int row = positions[i];
            int col = positions[i + 1];
            
            if (slotGrid[row, col] != null)
            {
                slotGrid[row, col].Highlight(true);
                slotGrid[row, col].AnimateSpinPreview();
            }
        }
    }
    
    private IEnumerator AutoSpinRoutine()
    {
        while (autoSpin)
        {
            yield return new WaitForSeconds(autoSpinDelay);
            if (!isSpinning)
            {
                Spin();
            }
        }
    }
    
    void Update()
    {
        // Manual spin trigger with spacebar
        if (Input.GetKeyDown(KeyCode.Space) && !isSpinning)
        {
            Spin();
        }
    }
    
    #if UNITY_EDITOR
    [ContextMenu("Test Spin")]
    public void TestSpin()
    {
        Spin();
    }
    
    [ContextMenu("Populate Random Icons")]
    public void PopulateRandom()
    {
        PopulateInitialBoard();
    }
    #endif
}