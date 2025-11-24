#!/usr/bin/env python
"""Validate GPU setup for ML training"""
import sys

def check_cuda():
    print("="*60)
    print("GPU Environment Validation")
    print("="*60)
    
    # Check PyTorch
    try:
        import torch
        print(f"✅ PyTorch version: {torch.__version__}")
    except ImportError:
        print("❌ PyTorch not installed")
        print("   Install with: pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121")
        return False
    
    # Check CUDA availability
    cuda_available = torch.cuda.is_available()
    print(f"{'✅' if cuda_available else '❌'} CUDA Available: {cuda_available}")
    
    if not cuda_available:
        print("❌ CUDA not available in PyTorch")
        print("   Possible fixes:")
        print("   1. Install CUDA-enabled PyTorch: pip install torch --index-url https://download.pytorch.org/whl/cu121")
        print("   2. Check NVIDIA drivers with: nvidia-smi")
        return False
    
    # GPU details
    gpu_count = torch.cuda.device_count()
    print(f"✅ GPU Count: {gpu_count}")
    
    for i in range(gpu_count):
        props = torch.cuda.get_device_properties(i)
        print(f"\n📊 GPU {i}: {props.name}")
        print(f"   Memory: {props.total_memory / 1e9:.2f} GB")
        print(f"   Compute Capability: {props.major}.{props.minor}")
        print(f"   Multi-Processors: {props.multi_processor_count}")
        
        vram_gb = props.total_memory / 1e9
        if vram_gb < 6:
            print(f"   ⚠️  Warning: {vram_gb:.1f}GB VRAM < 6GB recommended minimum")
        else:
            print(f"   ✅ VRAM sufficient for ML training")
    
    # Test tensor operation
    print("\n🧪 Testing GPU computation...")
    try:
        x = torch.rand(1000, 1000).cuda()
        y = torch.rand(1000, 1000).cuda()
        z = x @ y
        del x, y, z
        torch.cuda.empty_cache()
        print("✅ GPU computation test PASSED")
        return True
    except Exception as e:
        print(f"❌ GPU computation test FAILED: {e}")
        return False

if __name__ == "__main__":
    print("\n🚀 Starting GPU validation for ML Regime Detection project...\n")
    success = check_cuda()
    
    if success:
        print("\n" + "="*60)
        print("✅ GPU VALIDATION SUCCESSFUL")
        print("="*60)
        print("Your system is ready for ML training!")
        print("\nNext steps:")
        print("1. Install remaining dependencies: pip install -r requirements.txt")
        print("2. Download training data: python collect_market_data.py")
        print("3. Begin Phase 1 (Data Pipeline)")
        sys.exit(0)
    else:
        print("\n" + "="*60)
        print("❌ GPU VALIDATION FAILED")
        print("="*60)
        print("Please fix the issues above before proceeding.")
        sys.exit(1)
