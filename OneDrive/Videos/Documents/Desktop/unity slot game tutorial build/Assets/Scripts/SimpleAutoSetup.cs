using UnityEngine;

public class SimpleAutoSetup : MonoBehaviour
{
    public static void RunSetup()
    {
        Debug.Log("Starting Simple Auto Setup...");
        
        // Setup Camera
        Camera mainCamera = Camera.main;
        if (mainCamera != null)
        {
            mainCamera.backgroundColor = Color.black;
            mainCamera.orthographic = true;
            mainCamera.orthographicSize = 5;
            Debug.Log("Camera configured");
        }
        
        // Create GameBoard if needed
        GameObject gameBoard = GameObject.Find("GameBoard");
        if (gameBoard == null)
        {
            gameBoard = new GameObject("GameBoard");
            gameBoard.transform.position = Vector3.zero;
            Debug.Log("GameBoard created");
        }
        
        // Clean up existing slots
        foreach (Transform child in gameBoard.transform)
        {
            Destroy(child.gameObject);
        }
        
        // Create 5x3 grid of slots
        for (int row = 0; row < 3; row++)
        {
            for (int col = 0; col < 5; col++)
            {
                GameObject slot = GameObject.CreatePrimitive(PrimitiveType.Quad);
                slot.name = row + " " + col;
                slot.transform.parent = gameBoard.transform;
                
                float xPos = col * 2.0f - 4.0f;
                float yPos = row * 2.0f - 2.0f;
                slot.transform.localPosition = new Vector3(xPos, yPos, 0);
                slot.transform.localScale = new Vector3(1.5f, 1.5f, 1.0f);
                
                MeshRenderer renderer = slot.GetComponent<MeshRenderer>();
                if (renderer != null)
                {
                    renderer.material.color = new Color(0.5f, 0.5f, 0.5f, 1.0f);
                }
            }
        }
        Debug.Log("Created 15 slots");
        
        // Create colored icons
        CreateIcon("Blue", Color.blue, new Vector3(0, -5, 0));
        CreateIcon("Red", Color.red, new Vector3(2, -5, 0));
        CreateIcon("Green", Color.green, new Vector3(4, -5, 0));
        CreateIcon("Yellow", Color.yellow, new Vector3(-2, -5, 0));
        
        Debug.Log("Setup Complete!");
    }
    
    private static void CreateIcon(string name, Color color, Vector3 position)
    {
        GameObject existing = GameObject.Find(name);
        if (existing != null)
        {
            Destroy(existing);
        }
        
        GameObject icon = GameObject.CreatePrimitive(PrimitiveType.Sphere);
        icon.name = name;
        icon.transform.position = position;
        icon.transform.localScale = new Vector3(1.2f, 1.2f, 1.2f);
        
        MeshRenderer renderer = icon.GetComponent<MeshRenderer>();
        if (renderer != null)
        {
            renderer.material.color = color;
        }
        Debug.Log("Created " + name + " icon");
    }
    
    void Start()
    {
        // Auto run setup on start if needed
        if (GameObject.Find("GameBoard") == null)
        {
            RunSetup();
        }
    }
}