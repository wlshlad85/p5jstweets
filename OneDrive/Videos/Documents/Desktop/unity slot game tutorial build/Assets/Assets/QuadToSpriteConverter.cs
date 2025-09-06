
using UnityEditor;
using UnityEngine;

public class QuadToSpriteConverter : EditorWindow
{
    [MenuItem("Tools/Convert/Quads To Sprites")]
    public static void ShowWindow()
    {
        GetWindow<QuadToSpriteConverter>("Quad To Sprite Converter");
    }

    private void OnGUI()
    {
        GUILayout.Label("Converts selected 3D Quads to 2D Sprites", EditorStyles.boldLabel);

        if (GUILayout.Button("Convert Selected Quads"))
        {
            ConvertSelectedQuads();
        }
    }

    private static void ConvertSelectedQuads()
    {
        GameObject[] selectedObjects = Selection.gameObjects;

        if (selectedObjects == null || selectedObjects.Length == 0)
        {
            Debug.LogWarning("No GameObjects selected. Please select the 3D Quads you want to convert.");
            return;
        }

        foreach (GameObject obj in selectedObjects)
        {
            if (obj.GetComponent<MeshFilter>() != null && obj.GetComponent<MeshRenderer>() != null)
            {
                // Check if it's a quad by name or tag if needed, but for now, assume all selected with MeshFilter/Renderer are quads
                ConvertQuadToSprite(obj);
            }
            else
            {
                Debug.LogWarning($"Skipping {obj.name}: Not a 3D Quad (missing MeshFilter or MeshRenderer).");
            }
        }
        Debug.Log("Conversion process completed.");
    }

    private static void ConvertQuadToSprite(GameObject quadObject)
    {
        // Store original properties
        Vector3 originalPosition = quadObject.transform.position;
        Quaternion originalRotation = quadObject.transform.rotation;
        Vector3 originalScale = quadObject.transform.localScale;
        Color originalColor = Color.gray; // Default to gray as per requirement

        MeshRenderer meshRenderer = quadObject.GetComponent<MeshRenderer>();
        if (meshRenderer != null && meshRenderer.sharedMaterial != null)
        {
            originalColor = meshRenderer.sharedMaterial.color;
        }

        // Destroy existing mesh components
        DestroyImmediate(quadObject.GetComponent<MeshFilter>());
        DestroyImmediate(quadObject.GetComponent<MeshRenderer>());

        // Add Sprite Renderer
        SpriteRenderer spriteRenderer = quadObject.AddComponent<SpriteRenderer>();

        // Create a simple square sprite
        Texture2D texture = new Texture2D(1, 1);
        texture.SetPixel(0, 0, Color.white);
        texture.Apply();
        Sprite squareSprite = Sprite.Create(texture, new Rect(0, 0, 1, 1), new Vector2(0.5f, 0.5f), 1);
        spriteRenderer.sprite = squareSprite;

        // Apply original properties
        quadObject.transform.position = originalPosition;
        quadObject.transform.rotation = originalRotation;
        quadObject.transform.localScale = originalScale;
        spriteRenderer.color = originalColor;

        // Ensure the sprite is facing the camera correctly
        // For a 2D game, typically Z-axis points into the screen, so rotation around X can be 0.
        // If the original quad was flat on XY plane, then no rotation needed.
        // If it was flat on XZ plane, then it needs to rotate.
        // For now, assuming it's correctly oriented for 2D.
        
        Debug.Log($"Converted '{quadObject.name}' from 3D Quad to 2D Sprite.");
    }
}
