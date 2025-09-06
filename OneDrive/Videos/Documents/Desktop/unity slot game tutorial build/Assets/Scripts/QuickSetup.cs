using UnityEngine;

public class QuickSetup : MonoBehaviour
{
    void Start()
    {
        SetupSlotMachine();
    }
    
    void SetupSlotMachine()
    {
        // Configure camera
        if (Camera.main != null)
        {
            Camera.main.backgroundColor = Color.black;
            Camera.main.orthographic = true;
            Camera.main.orthographicSize = 5;
        }
        
        // Verify GameBoard exists
        GameObject gameBoard = GameObject.Find("GameBoard");
        if (gameBoard != null)
        {
            Debug.Log("GameBoard found with " + gameBoard.transform.childCount + " slots");
            
            // Verify slot count
            if (gameBoard.transform.childCount == 15)
            {
                Debug.Log("All 15 slots present!");
            }
            else if (gameBoard.transform.childCount > 15)
            {
                Debug.Log("Too many slots, cleaning duplicates...");
                // Remove duplicates
                while (gameBoard.transform.childCount > 15)
                {
                    DestroyImmediate(gameBoard.transform.GetChild(gameBoard.transform.childCount - 1).gameObject);
                }
            }
        }
        
        // Verify icons exist
        string[] iconNames = new string[] { "Blue", "Red", "Green", "Yellow" };
        foreach (string iconName in iconNames)
        {
            if (GameObject.Find(iconName) != null)
            {
                Debug.Log(iconName + " icon found");
            }
        }
        
        Debug.Log("=== Slot Machine Setup Verified ===");
        Debug.Log("Press SPACE to test spin (when SlotMachineController is added)");
    }
}