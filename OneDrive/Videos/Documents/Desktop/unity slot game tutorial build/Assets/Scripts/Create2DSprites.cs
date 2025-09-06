using UnityEngine;

public class Create2DSprites : MonoBehaviour
{
    public Sprite squareSprite;
    public Sprite circleSprite;
    
    void Start()
    {
        ConvertTo2D();
    }
    
    void ConvertTo2D()
    {
        Debug.Log("Converting to 2D sprites...");
        
        // Convert slots
        GameObject gameBoard = GameObject.Find("GameBoard");
        if (gameBoard != null)
        {
            foreach (Transform slot in gameBoard.transform)
            {
                // Check if it's a 3D object (has MeshRenderer)
                MeshRenderer mr = slot.GetComponent<MeshRenderer>();
                if (mr != null)
                {
                    // Remove 3D components
                    Destroy(mr);
                    MeshFilter mf = slot.GetComponent<MeshFilter>();
                    if (mf != null) Destroy(mf);
                    MeshCollider mc = slot.GetComponent<MeshCollider>();
                    if (mc != null) Destroy(mc);
                    
                    // Add 2D sprite renderer
                    SpriteRenderer sr = slot.gameObject.AddComponent<SpriteRenderer>();
                    sr.sprite = squareSprite; // Assign in Inspector
                    sr.color = new Color(0.5f, 0.5f, 0.5f, 1.0f); // Gray
                    
                    Debug.Log($"Converted slot {slot.name} to 2D");
                }
            }
        }
        
        // Convert icons
        string[] iconNames = { "Blue", "Red", "Green", "Yellow" };
        Color[] colors = { Color.blue, Color.red, Color.green, Color.yellow };
        
        for (int i = 0; i < iconNames.Length; i++)
        {
            GameObject icon = GameObject.Find(iconNames[i]);
            if (icon != null)
            {
                MeshRenderer mr = icon.GetComponent<MeshRenderer>();
                if (mr != null)
                {
                    // Remove 3D components
                    Destroy(mr);
                    MeshFilter mf = icon.GetComponent<MeshFilter>();
                    if (mf != null) Destroy(mf);
                    SphereCollider sc = icon.GetComponent<SphereCollider>();
                    if (sc != null) Destroy(sc);
                    
                    // Add 2D sprite renderer
                    SpriteRenderer sr = icon.AddComponent<SpriteRenderer>();
                    sr.sprite = circleSprite; // Assign in Inspector
                    sr.color = colors[i];
                    sr.sortingOrder = 1; // Above slots
                    
                    Debug.Log($"Converted {iconNames[i]} to 2D");
                }
            }
        }
        
        Debug.Log("2D conversion complete!");
    }
}