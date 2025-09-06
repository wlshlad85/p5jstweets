using UnityEngine;
using System.Collections;

public class Slot : MonoBehaviour
{
    [Header("Slot Properties")]
    [SerializeField] private int row;
    [SerializeField] private int column;
    [SerializeField] private GameObject currentIcon;
    
    [Header("Visual Settings")]
    [SerializeField] private Color normalColor = Color.gray;
    [SerializeField] private Color highlightColor = new Color(0.7f, 0.7f, 0.7f, 1f);
    [SerializeField] private float slotScale = 1.5f;
    
    private MeshRenderer meshRenderer;
    private bool isHighlighted = false;
    
    void Awake()
    {
        meshRenderer = GetComponent<MeshRenderer>();
        
        ParseNameForPosition();
        SetupVisuals();
    }
    
    private void ParseNameForPosition()
    {
        string[] parts = gameObject.name.Split(' ');
        if (parts.Length == 2)
        {
            if (int.TryParse(parts[0], out int parsedRow))
            {
                row = parsedRow;
            }
            
            if (int.TryParse(parts[1], out int parsedCol))
            {
                column = parsedCol;
            }
        }
    }
    
    private void SetupVisuals()
    {
        transform.localScale = Vector3.one * slotScale;
        
        if (meshRenderer != null && meshRenderer.sharedMaterial != null)
        {
            meshRenderer.sharedMaterial.color = normalColor;
        }
    }
    
    public void SetIcon(GameObject iconPrefab)
    {
        ClearIcon();
        
        if (iconPrefab != null)
        {
            currentIcon = Instantiate(iconPrefab, transform.position, Quaternion.identity, transform);
            currentIcon.transform.localPosition = Vector3.zero;
            currentIcon.transform.localPosition = new Vector3(0, 0, -0.1f);
        }
    }
    
    public void SetIconFromLibrary(IconType type)
    {
        IconLibrary library = IconLibrary.Instance;
        if (library != null)
        {
            ClearIcon();
            currentIcon = library.SpawnIcon(type, transform.position, transform);
            if (currentIcon != null)
            {
                currentIcon.transform.localPosition = new Vector3(0, 0, -0.1f);
            }
        }
    }
    
    public void ClearIcon()
    {
        if (currentIcon != null)
        {
            Destroy(currentIcon);
            currentIcon = null;
        }
    }
    
    public void Highlight(bool highlight)
    {
        isHighlighted = highlight;
        Color targetColor = highlight ? highlightColor : normalColor;
        
        if (meshRenderer != null && meshRenderer.sharedMaterial != null)
        {
            meshRenderer.sharedMaterial.color = targetColor;
        }
    }
    
    public bool HasIcon()
    {
        return currentIcon != null;
    }
    
    public GameObject GetIcon()
    {
        return currentIcon;
    }
    
    public int GetRow()
    {
        return row;
    }
    
    public int GetColumn()
    {
        return column;
    }
    
    public Vector2Int GetGridPosition()
    {
        return new Vector2Int(column, row);
    }
    
    public void SetGridPosition(int newRow, int newColumn)
    {
        row = newRow;
        column = newColumn;
        gameObject.name = $"{row} {column}";
    }
    
    public void AnimateSpinPreview()
    {
        if (currentIcon != null)
        {
            StartCoroutine(AnimateScale());
        }
    }
    
    private IEnumerator AnimateScale()
    {
        if (currentIcon == null) yield break;
        
        float duration = 0.3f;
        float elapsed = 0f;
        Vector3 startScale = Vector3.one * 1.1f;
        Vector3 endScale = Vector3.one;
        
        currentIcon.transform.localScale = startScale;
        
        while (elapsed < duration)
        {
            elapsed += Time.deltaTime;
            float t = elapsed / duration;
            float easedT = EaseOutBack(t);
            currentIcon.transform.localScale = Vector3.Lerp(startScale, endScale, easedT);
            yield return null;
        }
        
        currentIcon.transform.localScale = endScale;
    }
    
    private float EaseOutBack(float t)
    {
        float c1 = 1.70158f;
        float c3 = c1 + 1;
        return 1 + c3 * Mathf.Pow(t - 1, 3) + c1 * Mathf.Pow(t - 1, 2);
    }
    
    #if UNITY_EDITOR
    void OnDrawGizmosSelected()
    {
        Gizmos.color = Color.cyan;
        Gizmos.DrawWireCube(transform.position, Vector3.one * slotScale);
        
        UnityEditor.Handles.Label(
            transform.position + Vector3.up * (slotScale * 0.6f), 
            $"Slot [{row}, {column}]"
        );
    }
    #endif
}