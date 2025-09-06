using UnityEngine;
using System.Collections.Generic;

[System.Serializable]
public enum IconType
{
    Blue,
    Red,
    Green,
    Yellow
}

public class IconLibrary : MonoBehaviour
{
    [Header("Icon Prefabs")]
    [SerializeField] private GameObject bluePrefab;
    [SerializeField] private GameObject redPrefab;
    [SerializeField] private GameObject greenPrefab;
    [SerializeField] private GameObject yellowPrefab;
    
    [Header("Icon Configuration")]
    [SerializeField] private float iconScale = 1.2f;
    
    private Dictionary<IconType, GameObject> iconPrefabs;
    private static IconLibrary instance;
    
    public static IconLibrary Instance
    {
        get
        {
            if (instance == null)
            {
                instance = FindObjectOfType<IconLibrary>();
                if (instance == null)
                {
                    GameObject libraryObject = new GameObject("IconLibrary");
                    instance = libraryObject.AddComponent<IconLibrary>();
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
        InitializeLibrary();
    }
    
    private void InitializeLibrary()
    {
        iconPrefabs = new Dictionary<IconType, GameObject>
        {
            { IconType.Blue, bluePrefab },
            { IconType.Red, redPrefab },
            { IconType.Green, greenPrefab },
            { IconType.Yellow, yellowPrefab }
        };
        
        CreateDefaultPrefabsIfMissing();
    }
    
    private void CreateDefaultPrefabsIfMissing()
    {
        if (bluePrefab == null)
        {
            bluePrefab = CreateDefaultIcon(IconType.Blue, Color.blue);
        }
        
        if (redPrefab == null)
        {
            redPrefab = CreateDefaultIcon(IconType.Red, Color.red);
        }
        
        if (greenPrefab == null)
        {
            greenPrefab = CreateDefaultIcon(IconType.Green, Color.green);
        }
        
        if (yellowPrefab == null)
        {
            yellowPrefab = CreateDefaultIcon(IconType.Yellow, Color.yellow);
        }
        
        iconPrefabs[IconType.Blue] = bluePrefab;
        iconPrefabs[IconType.Red] = redPrefab;
        iconPrefabs[IconType.Green] = greenPrefab;
        iconPrefabs[IconType.Yellow] = yellowPrefab;
    }
    
    private GameObject CreateDefaultIcon(IconType type, Color color)
    {
        GameObject icon = GameObject.CreatePrimitive(PrimitiveType.Sphere);
        icon.name = type.ToString();
        
        MeshRenderer renderer = icon.GetComponent<MeshRenderer>();
        if (renderer != null && renderer.sharedMaterial != null)
        {
            renderer.sharedMaterial.color = color;
        }
        
        icon.transform.localScale = Vector3.one * iconScale;
        icon.SetActive(false);
        
        return icon;
    }
    
    public GameObject GetIconPrefab(IconType type)
    {
        if (iconPrefabs != null && iconPrefabs.ContainsKey(type))
        {
            return iconPrefabs[type];
        }
        
        Debug.LogWarning($"Icon prefab for {type} not found!");
        return null;
    }
    
    public GameObject SpawnIcon(IconType type, Vector3 position, Transform parent = null)
    {
        GameObject prefab = GetIconPrefab(type);
        
        if (prefab != null)
        {
            GameObject icon = Instantiate(prefab, position, Quaternion.identity, parent);
            icon.SetActive(true);
            icon.transform.localScale = Vector3.one * iconScale;
            return icon;
        }
        
        return null;
    }
    
    public GameObject SpawnRandomIcon(Vector3 position, Transform parent = null)
    {
        IconType[] types = (IconType[])System.Enum.GetValues(typeof(IconType));
        IconType randomType = types[Random.Range(0, types.Length)];
        return SpawnIcon(randomType, position, parent);
    }
    
    public void SetIconScale(float scale)
    {
        iconScale = scale;
    }
    
    public float GetIconScale()
    {
        return iconScale;
    }
    
    #if UNITY_EDITOR
    [ContextMenu("Create Test Icons")]
    public void CreateTestIcons()
    {
        float xOffset = 0;
        foreach (IconType type in System.Enum.GetValues(typeof(IconType)))
        {
            Vector3 position = new Vector3(xOffset, 5, 0);
            SpawnIcon(type, position);
            xOffset += 2;
        }
    }
    #endif
}