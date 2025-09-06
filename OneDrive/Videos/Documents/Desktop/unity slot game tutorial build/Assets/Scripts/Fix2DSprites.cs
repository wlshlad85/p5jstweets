using UnityEngine;
using UnityEditor;

#if UNITY_EDITOR
public class Fix2DSprites : MonoBehaviour
{
    [MenuItem("Slot Machine/Fix - Convert to 2D Sprites")]
    public static void ConvertTo2DSprites()
    {
        Debug.Log("=== Converting to proper 2D Sprites ===");
        
        // Fix all slots to be 2D Square sprites
        FixSlots();
        
        // Fix all icons to be 2D Circle sprites  
        FixIcons();
        
        Debug.Log("=== Conversion Complete! ===");
    }
    
    static void FixSlots()
    {
        GameObject gameBoard = GameObject.Find("GameBoard");
        if (gameBoard == null)
        {
            Debug.LogError("GameBoard not found!");
            return;
        }
        
        // Store slot data
        System.Collections.Generic.List<SlotData> slots = new System.Collections.Generic.List<SlotData>();
        
        foreach (Transform child in gameBoard.transform)
        {
            slots.Add(new SlotData
            {
                name = child.name,
                position = child.localPosition,
                scale = child.localScale
            });
        }
        
        // Clear old 3D quads
        while (gameBoard.transform.childCount > 0)
        {
            DestroyImmediate(gameBoard.transform.GetChild(0).gameObject);
        }
        
        // Create new 2D Square sprites
        foreach (var slotData in slots)
        {
            // Create 2D sprite object
            GameObject slot = new GameObject(slotData.name);
            slot.transform.parent = gameBoard.transform;
            slot.transform.localPosition = slotData.position;
            
            // Add SpriteRenderer component
            SpriteRenderer sr = slot.AddComponent<SpriteRenderer>();
            
            // Load Square sprite (built-in Unity sprite)
            Sprite squareSprite = AssetDatabase.LoadAssetAtPath<Sprite>("Assets/Square.png");
            if (squareSprite == null)
            {
                // Try to find built-in sprite
                squareSprite = Resources.Load<Sprite>("Square");
            }
            
            if (squareSprite != null)
            {
                sr.sprite = squareSprite;
            }
            else
            {
                // Create a white square as fallback
                sr.sprite = CreateSquareSprite();
            }
            
            // Set gray color
            sr.color = new Color(0.5f, 0.5f, 0.5f, 1.0f);
            
            // Set scale
            slot.transform.localScale = slotData.scale;
            
            // Add Slot component
            slot.AddComponent<Slot>();
            
            Debug.Log($"Created 2D slot: {slotData.name}");
        }
    }
    
    static void FixIcons()
    {
        string[] iconNames = { "Blue", "Red", "Green", "Yellow" };
        Color[] colors = { Color.blue, Color.red, Color.green, Color.yellow };
        
        for (int i = 0; i < iconNames.Length; i++)
        {
            GameObject oldIcon = GameObject.Find(iconNames[i]);
            if (oldIcon != null)
            {
                Vector3 position = oldIcon.transform.position;
                Vector3 scale = oldIcon.transform.localScale;
                
                // Delete old 3D sphere
                DestroyImmediate(oldIcon);
                
                // Create new 2D sprite
                GameObject newIcon = new GameObject(iconNames[i]);
                newIcon.transform.position = position;
                
                // Add SpriteRenderer
                SpriteRenderer sr = newIcon.AddComponent<SpriteRenderer>();
                
                // Load Circle sprite
                Sprite circleSprite = AssetDatabase.LoadAssetAtPath<Sprite>("Assets/Circle.png");
                if (circleSprite == null)
                {
                    circleSprite = Resources.Load<Sprite>("Circle");
                }
                
                if (circleSprite != null)
                {
                    sr.sprite = circleSprite;
                }
                else
                {
                    sr.sprite = CreateCircleSprite();
                }
                
                // Set color
                sr.color = colors[i];
                
                // Set scale
                newIcon.transform.localScale = scale;
                
                // Set sorting order to be above slots
                sr.sortingOrder = 1;
                
                Debug.Log($"Created 2D icon: {iconNames[i]}");
            }
        }
    }
    
    // Helper to create a square sprite if built-in not found
    static Sprite CreateSquareSprite()
    {
        Texture2D texture = new Texture2D(64, 64);
        Color[] pixels = new Color[64 * 64];
        for (int i = 0; i < pixels.Length; i++)
        {
            pixels[i] = Color.white;
        }
        texture.SetPixels(pixels);
        texture.Apply();
        
        return Sprite.Create(texture, new Rect(0, 0, 64, 64), new Vector2(0.5f, 0.5f), 64);
    }
    
    // Helper to create a circle sprite if built-in not found
    static Sprite CreateCircleSprite()
    {
        Texture2D texture = new Texture2D(64, 64);
        Color[] pixels = new Color[64 * 64];
        
        Vector2 center = new Vector2(32, 32);
        float radius = 30;
        
        for (int y = 0; y < 64; y++)
        {
            for (int x = 0; x < 64; x++)
            {
                float distance = Vector2.Distance(new Vector2(x, y), center);
                if (distance <= radius)
                {
                    pixels[y * 64 + x] = Color.white;
                }
                else
                {
                    pixels[y * 64 + x] = Color.clear;
                }
            }
        }
        
        texture.SetPixels(pixels);
        texture.Apply();
        
        return Sprite.Create(texture, new Rect(0, 0, 64, 64), new Vector2(0.5f, 0.5f), 64);
    }
    
    class SlotData
    {
        public string name;
        public Vector3 position;
        public Vector3 scale;
    }
}
#endif