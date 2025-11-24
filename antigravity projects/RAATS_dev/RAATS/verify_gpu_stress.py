import torch
import time
import subprocess
import sys

def get_nvidia_metrics():
    try:
        result = subprocess.check_output(
            ['nvidia-smi', '--query-gpu=utilization.gpu,utilization.memory,fan.speed,temperature.gpu,memory.used,memory.total', '--format=csv,noheader,nounits'],
            encoding='utf-8'
        )
        return result.strip().split(', ')
    except Exception as e:
        return ["N/A"] * 6

def stress_test():
    print("GPU Stress Test Started")
    print("-" * 40)
    
    if not torch.cuda.is_available():
        print("CUDA NOT AVAILABLE! Aborting.")
        return

    device = torch.device("cuda")
    print(f"Device: {torch.cuda.get_device_name(0)}")
    
    # Baseline metrics
    gpu_util, mem_util, fan, temp, mem_used, mem_total = get_nvidia_metrics()
    print(f"Baseline: GPU: {gpu_util}%, Mem: {mem_util}%, Fan: {fan}%, Temp: {temp}C")
    
    # Create large tensors (approx 2GB each)
    # 10000x10000 float32 = 100M elements * 4 bytes = 400MB
    # Let's go bigger: 20000x20000 = 400M * 4 = 1.6GB
    N = 15000 
    print(f"Allocating tensors of size {N}x{N}...")
    
    try:
        x = torch.randn(N, N, device=device)
        y = torch.randn(N, N, device=device)
        
        print("Running matrix multiplications (10 iterations)...")
        start_time = time.time()
        
        for i in range(10):
            # Heavy computation
            z = torch.matmul(x, y)
            torch.cuda.synchronize() # Wait for completion
            
            # Log metrics mid-run
            if i % 2 == 0:
                gpu_util, mem_util, fan, temp, mem_used, mem_total = get_nvidia_metrics()
                print(f"Iter {i}: GPU: {gpu_util}%, Mem: {mem_util}%, Fan: {fan}%, Temp: {temp}C, VRAM: {mem_used}/{mem_total}MB")
                
        end_time = time.time()
        print(f"\nTest Complete. Duration: {end_time - start_time:.2f}s")
        
    except Exception as e:
        print(f"Error during test: {e}")

if __name__ == "__main__":
    stress_test()
