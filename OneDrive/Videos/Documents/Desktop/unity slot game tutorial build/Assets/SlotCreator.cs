using UnityEngine;
using UnityEditor;

public class SlotCreator : MonoBehaviour
{
    [MenuItem("Tools/Create Slot Grid")]
    public static void CreateSlotGrid()
    {
        GameObject gameBoard = GameObject.Find("GameBoard");
        if (gameBoard == null)
        {
            Debug.LogError("GameBoard not found!");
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
                    renderer.sharedMaterial.color = new Color(0.5f, 0.5f, 0.5f, 1.0f);
                }
            }
        }
        
        Debug.Log("Created 5x3 slot grid with 15 slots");
    }
}