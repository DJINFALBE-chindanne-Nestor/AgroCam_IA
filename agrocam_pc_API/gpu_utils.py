"""
gpu_utils.py — AgroCam IA v5.5
Accélération matérielle multi-GPU : NVIDIA CUDA · Intel HD/UHD/Arc · AMD Radeon APU
Optimisé Windows 10 — détection via WMI, OpenVINO, DirectML, PyTorch
"""
from __future__ import annotations
import os
import sys
from typing import Optional, Dict, Tuple, List


def _detect_gpu_wmi() -> List[Dict]:
    """
    Détecte tous les GPUs via WMI sans jamais ouvrir de fenêtre PowerShell.
    Tous les chemins sont encapsulés dans try/except → jamais de crash.
    """
    # ── Hors Windows : WMI n'existe pas, retourner liste vide immédiatement ──
    if sys.platform != "win32":
        return []

    gpus: List[Dict] = []

    # Niveau 1 : module 'wmi' (API COM pure — recommandé, zéro sous-processus)
    try:
        import wmi  # pip install wmi
        c = wmi.WMI()
        for ctrl in c.Win32_VideoController():
            name = (getattr(ctrl, "Name", "") or "").strip()
            if not name:
                continue
            ram_bytes = getattr(ctrl, "AdapterRAM", 0) or 0
            try:
                vram_mb = int(ram_bytes) // (1024 * 1024)
            except Exception:
                vram_mb = 0
            if vram_mb > 60000:
                vram_mb = 0   # overflow WMI 32 bits
            gpus.append({
                "name":    name,
                "vram_mb": vram_mb if vram_mb > 0 else None,
                "driver":  (getattr(ctrl, "DriverVersion", "") or "").strip(),
            })
        if gpus:
            return gpus
    except Exception:
        pass

    # Niveau 2 : win32com (pywin32) — COM direct, zéro sous-processus

    try:
        import win32com.client  # pip install pywin32
        wbem = win32com.client.GetObject("winmgmts://./root/cimv2")
        for ctrl in wbem.ExecQuery("SELECT Name, AdapterRAM, DriverVersion FROM Win32_VideoController"):
            name = (getattr(ctrl, "Name", "") or "").strip()
            if not name:
                continue
            ram_bytes = getattr(ctrl, "AdapterRAM", 0) or 0
            try:
                vram_mb = int(ram_bytes) // (1024 * 1024)
            except Exception:
                vram_mb = 0
            if vram_mb > 60000:
                vram_mb = 0
            gpus.append({
                "name":    name,
                "vram_mb": vram_mb if vram_mb > 0 else None,
                "driver":  (getattr(ctrl, "DriverVersion", "") or "").strip(),
            })
        if gpus:
            return gpus
    except Exception:
        pass

    # Niveau 3 : subprocess PowerShell — DERNIER RECOURS

    try:
        import subprocess
        import json as _json

        _STARTF_USESHOWWINDOW = 0x00000001
        _SW_HIDE              = 0
        _CREATE_NO_WINDOW     = 0x08000000
        _DETACHED_PROCESS     = 0x00000008

        si = subprocess.STARTUPINFO()
        si.dwFlags    |= _STARTF_USESHOWWINDOW
        si.wShowWindow = _SW_HIDE

        cmd_ps = (
            "Get-WmiObject Win32_VideoController "
            "| Select-Object Name, AdapterRAM, DriverVersion "
            "| ConvertTo-Json"
        )
        result = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-NonInteractive",
                "-WindowStyle", "Hidden",
                "-Command", cmd_ps,
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=8,
            startupinfo=si,
            creationflags=_CREATE_NO_WINDOW | _DETACHED_PROCESS,
        )
        if result.returncode == 0 and result.stdout:
            raw = _json.loads(result.stdout.decode("utf-8", errors="replace").strip())
            if isinstance(raw, dict):
                raw = [raw]
            for item in raw:
                name = (item.get("Name") or "").strip()
                if not name:
                    continue
                ram_bytes = item.get("AdapterRAM") or 0
                try:
                    vram_mb = int(ram_bytes) // (1024 * 1024)
                except Exception:
                    vram_mb = 0
                if vram_mb > 60000:
                    vram_mb = 0
                gpus.append({
                    "name":    name,
                    "vram_mb": vram_mb if vram_mb > 0 else None,
                    "driver":  (item.get("DriverVersion") or "").strip(),
                })
    except Exception:
        pass

    return gpus


def _classify_gpu(name: str) -> str:
    """Retourne 'nvidia' | 'intel' | 'amd' | 'unknown'."""
    n = name.lower()
    if any(k in n for k in ["nvidia","geforce","quadro","tesla","rtx","gtx"]):
        return "nvidia"
    if any(k in n for k in ["intel","hd graphics","uhd graphics","iris","arc","xe "]):
        return "intel"
    if any(k in n for k in ["amd","radeon","rx ","vega","polaris","navi","rdna","firepro"]):
        return "amd"
    return "unknown"


def detect_gpu() -> Dict:
    """
    Détecte le meilleur backend GPU disponible.
    Priorité : CUDA -> OpenVINO GPU - > DirectML -> OpenCL -> CPU.
    Supporte Intel HD/UHD, AMD Radeon APU, NVIDIA sur Windows 10.
    """
    info: Dict = {
        "available":    False,
        "backend":      "cpu",
        "vendor":       "cpu",
        "device_name":  "CPU",
        "vram_mb":      None,
        "cuda_version": None,
        "torch_cuda":   False,
        "openvino_gpu": False,
        "directml":     False,
        "opencl":       False,
        "all_gpus":     [],
    }

    # WMI — enrichit all_gpus
    wmi_gpus = _detect_gpu_wmi()
    info["all_gpus"] = wmi_gpus

    def _vram_from_wmi(vendor: str) -> Optional[int]:
        for wg in wmi_gpus:
            if _classify_gpu(wg["name"]) == vendor and wg.get("vram_mb"):
                return wg["vram_mb"]
        return None

    # 1. PyTorch CUDA (NVIDIA)
    try:
        import torch
        if torch.cuda.is_available():
            name = torch.cuda.get_device_name(0)
            info.update({
                "available":    True,
                "backend":      "cuda",
                "vendor":       "nvidia",
                "torch_cuda":   True,
                "device_name":  name,
                "cuda_version": str(torch.version.cuda or ""),
            })
            try:
                props = torch.cuda.get_device_properties(0)
                info["vram_mb"] = props.total_memory // (1024 * 1024)
            except Exception:
                pass
            return info
    except (ImportError, OSError):
        pass

    # 2. OpenVINO GPU (Intel HD/UHD/Arc + AMD Radeon)
    try:
        from openvino import Core
        core = Core()
        devs = [d for d in core.available_devices if "GPU" in d]
        if devs:
            try:
                full_name = core.get_property(devs[0], "FULL_DEVICE_NAME")
            except Exception:
                full_name = devs[0]
            vendor = _classify_gpu(full_name)
            info.update({
                "available":    True,
                "backend":      "openvino_gpu",
                "vendor":       vendor,
                "openvino_gpu": True,
                "device_name":  full_name,
                "vram_mb":      _vram_from_wmi(vendor),
            })
            return info
    except Exception:
        pass

    # 3. DirectML (Intel + AMD, Windows 10/11)
    try:
        import torch_directml
        dml_name = torch_directml.device_name(torch_directml.default_device())
        vendor   = _classify_gpu(dml_name)
        info.update({
            "available":   True,
            "backend":     "directml",
            "vendor":      vendor,
            "directml":    True,
            "device_name": dml_name,
            "vram_mb":     _vram_from_wmi(vendor),
        })
        return info
    except (ImportError, Exception):
        pass

    #  4. OpenCL
    try:
        import pyopencl as cl
        for pf in cl.get_platforms():
            gdevs = pf.get_devices(device_type=cl.device_type.GPU)
            if gdevs:
                name   = gdevs[0].name.strip()
                vendor = _classify_gpu(name)
                vram   = None
                try:
                    vram = gdevs[0].global_mem_size // (1024 * 1024)
                except Exception:
                    pass
                info.update({
                    "available":   True,
                    "backend":     "opencl",
                    "vendor":      vendor,
                    "opencl":      True,
                    "device_name": name,
                    "vram_mb":     vram,
                })
                return info
    except (ImportError, Exception):
        pass

    # Fallback CPU — on remonte quand même le GPU WMI
    for wg in wmi_gpus:
        v = _classify_gpu(wg["name"])
        if v in ("intel", "amd", "nvidia"):
            info["device_name"] = wg["name"]
            info["vendor"]      = v
            info["vram_mb"]     = wg.get("vram_mb")
            break

    return info


_GPU_INFO: Optional[Dict] = None


def get_gpu_info(cached: bool = True) -> Dict:
    global _GPU_INFO
    if cached and _GPU_INFO is not None:
        return _GPU_INFO
    _GPU_INFO = detect_gpu()
    return _GPU_INFO


def invalidate_gpu_cache():
    global _GPU_INFO
    _GPU_INFO = None

#  Sélection device optimal

def get_torch_device() -> str:
    """CUDA -> DirectML -> CPU."""
    g = get_gpu_info()
    if g["torch_cuda"]:
        return "cuda"
    if g["directml"]:
        try:
            import torch_directml
            return str(torch_directml.device())
        except Exception:
            pass
    return "cpu"


def get_openvino_device() -> str:
    """GPU (Intel/AMD) → AUTO → CPU."""
    try:
        from openvino import Core
        core    = Core()
        devices = core.available_devices
        if any("GPU" in d for d in devices):
            return "GPU"
        if "AUTO" in devices:
            return "AUTO"
    except Exception:
        pass
    return "CPU"


def get_onnx_providers() -> List[str]:
    """
    Liste ordonnée de providers ONNX selon le GPU détecté.
    Intel ,AMD, NVIDIA
    """
    try:
        import onnxruntime as ort
        available = ort.get_available_providers()
    except ImportError:
        return ["CPUExecutionProvider"]

    g = get_gpu_info()
    preferred: List[str] = []

    if g["vendor"] == "nvidia" and g["torch_cuda"]:
        if "CUDAExecutionProvider" in available:
            preferred.append("CUDAExecutionProvider")

    if g["vendor"] == "intel":
        for ep in ["OpenVINOExecutionProvider", "DnnlExecutionProvider"]:
            if ep in available:
                preferred.append(ep)

    if g["vendor"] == "amd":
        for ep in ["DirectMLExecutionProvider", "OpenVINOExecutionProvider"]:
            if ep in available:
                preferred.append(ep)

    if "CPUExecutionProvider" in available:
        preferred.append("CPUExecutionProvider")

    return preferred or available

#  Chargement modèles

def load_onnx_with_gpu(model_path: str) -> Optional[object]:
    """Charge un modèle ONNX avec le meilleur provider GPU disponible."""
    try:
        import onnxruntime as ort
        providers = get_onnx_providers()
        session   = ort.InferenceSession(model_path, providers=providers)
        used      = session.get_providers()[0] if session.get_providers() else "?"
        print(f"  ✅ ONNX Runtime — Provider : {used}")
        return session
    except ImportError:
        pass
    except Exception as e:
        print(f"  ⚠️ ONNX Runtime erreur : {e}")
    return None


def load_openvino_model_gpu(model_path: str) -> Optional[object]:
    """Charge un modèle OpenVINO sur GPU Intel/AMD si disponible, CPU sinon."""
    try:
        from openvino import Core
        core     = Core()
        model    = core.read_model(model_path)
        device   = get_openvino_device()
        compiled = core.compile_model(model, device)
        print(f"  ✅ OpenVINO — Device : {device}")
        return compiled
    except Exception as e:
        print(f"  ⚠️ OpenVINO erreur : {e}")
    return None


def preprocess_with_gpu_if_available(
    img_array: "np.ndarray",
    target_size: Tuple[int, int] = (224, 224),
) -> "np.ndarray":
    """Resize image accéléré GPU """
    import numpy as np
    g = get_gpu_info()

    if g["torch_cuda"]:
        try:
            import torch, torch.nn.functional as F
            t = torch.from_numpy(img_array).permute(2,0,1).unsqueeze(0).float().cuda()
            t = F.interpolate(t, size=target_size, mode="bilinear", align_corners=False)
            return t.squeeze(0).permute(1,2,0).cpu().numpy()
        except Exception:
            pass

    if g["directml"]:
        try:
            import torch, torch.nn.functional as F, torch_directml
            dev = torch_directml.device()
            t = torch.from_numpy(img_array).permute(2,0,1).unsqueeze(0).float().to(dev)
            t = F.interpolate(t, size=target_size, mode="bilinear", align_corners=False)
            return t.squeeze(0).permute(1,2,0).cpu().numpy()
        except Exception:
            pass

    from PIL import Image
    pil = Image.fromarray(img_array.astype("uint8")).resize(target_size, Image.BILINEAR)
    return np.array(pil, dtype=np.float32)

#  Résumé UI


def gpu_status_line() -> str:
    """Ligne courte pour la barre de titre."""
    g = get_gpu_info()
    v_icon  = {"nvidia":"🟢","intel":"🔵","amd":"🔴"}.get(g.get("vendor",""),"🖥️")
    v_label = {"nvidia":"NVIDIA","intel":"Intel","amd":"AMD"}.get(g.get("vendor",""),"")
    vram    = f" {g['vram_mb']}MB" if g.get("vram_mb") else ""

    if not g["available"]:
        name = g.get("device_name","")
        if name and name != "CPU":
            return f"{v_icon} {name}{vram} (CPU actif)"
        return "🖥️ CPU (pas de GPU accéléré)"

    backend_short = {
        "cuda":"CUDA","openvino_gpu":"OpenVINO","directml":"DirectML","opencl":"OpenCL"
    }.get(g["backend"], g["backend"])
    return f"{v_icon} {v_label} · {g['device_name']}{vram} [{backend_short}]"


def gpu_full_report() -> str:
    """Rapport détaillé multi-GPU pour la page Réglages."""
    g     = get_gpu_info()
    lines: List[str] = []

    vendor  = g.get("vendor","cpu")
    v_icons = {"nvidia":"🟢","intel":"🔵","amd":"🔴","cpu":"⚪"}
    v_names = {"nvidia":"NVIDIA","intel":"Intel HD/UHD/Arc","amd":"AMD Radeon","cpu":"CPU"}
    icon    = v_icons.get(vendor,"⚪")
    vram_s  = f"  ({g['vram_mb']} MB VRAM)" if g.get("vram_mb") else ""

    if g["available"]:
        lines.append(f"{icon}  {g['device_name']}{vram_s}")
        backend_ok = {
            "cuda":         "✅ CUDA — accélération NVIDIA maximale",
            "openvino_gpu": "✅ OpenVINO GPU — accélération Intel/AMD active",
            "directml":     "✅ DirectML — accélération Windows 10/11 active",
            "opencl":       "✅ OpenCL GPU — accélération active",
        }
        lines.append(f"   {backend_ok.get(g['backend'], g['backend'])}")
    else:
        lines.append(f"{icon}  {g.get('device_name','CPU')}{vram_s}")
        lines.append(f"   ⚠️ Aucun backend GPU logiciel actif — calcul sur CPU")
        if vendor == "intel":
            lines.append("   💡 Activer : pip install openvino")
        elif vendor == "amd":
            lines.append("   💡 Activer : pip install torch-directml  ou  pip install openvino")

    # Tous les adaptateurs WMI
    all_gpus = g.get("all_gpus", [])
    if all_gpus:
        lines.append("─" * 36)
        lines.append("Adaptateurs graphiques détectés :")
        for wg in all_gpus:
            v   = _classify_gpu(wg["name"])
            ic  = v_icons.get(v,"⚪")
            vr  = f"  {wg['vram_mb']} MB" if wg.get("vram_mb") else ""
            lines.append(f"   {ic} {wg['name']}{vr}")

    return "\n".join(lines)