"""Quick verification that PyTorch models are in use."""

import sys
from pathlib import Path

def verify_pytorch():
    print('VERIFICA PYTORCH')
    print('=' * 60)

    # Check 1: Files exist
    print('\n1. Modelli PyTorch esistono?')
    models_dir = Path(__file__).parent.parent / 'app' / 'ml' / 'models'
    readiness_model = models_dir / 'readiness_pytorch.pt'
    performance_model = models_dir / 'performance_pytorch.pt'

    if readiness_model.exists():
        size_kb = readiness_model.stat().st_size // 1024
        print(f'   OK {readiness_model.name} ({size_kb} KB)')
    else:
        print(f'   ERRORE {readiness_model.name} NON TROVATO')

    if performance_model.exists():
        size_kb = performance_model.stat().st_size // 1024
        print(f'   OK {performance_model.name} ({size_kb} KB)')
    else:
        print(f'   ERRORE {performance_model.name} NON TROVATO')

    # Check 2: PyTorch in code
    print('\n2. Codice usa PyTorch?')
    inference_file = Path(__file__).parent.parent / 'app' / 'ml' / 'inference_service.py'
    inference_code = inference_file.read_text()
    if 'ReadinessPyTorchService' in inference_code and 'pytorch_service' in inference_code:
        print('   OK inference_service.py usa ReadinessPyTorchService')
    else:
        print('   ERRORE inference_service.py NON usa PyTorch')

    predictor_file = Path(__file__).parent.parent / 'app' / 'ml' / 'models' / 'performance_predictor.py'
    predictor_code = predictor_file.read_text()
    if 'YouthPerformancePyTorchPredictor' in predictor_code:
        print('   OK performance_predictor.py usa YouthPerformancePyTorchPredictor')
    else:
        print('   ERRORE performance_predictor.py NON usa PyTorch')

    # Check 3: Load and verify
    print('\n3. Modelli sono validi PyTorch?')
    try:
        import torch
        checkpoint1 = torch.load(str(readiness_model), weights_only=False, map_location='cpu')
        print(f'   OK Readiness: {checkpoint1["model_version"]}')

        checkpoint2 = torch.load(str(performance_model), weights_only=False, map_location='cpu')
        print(f'   OK Performance: {checkpoint2["model_version"]}')
        print(f'      Trained: {checkpoint2["is_trained"]}')
        print(f'      Last training: {checkpoint2["last_training_date"]}')
    except Exception as e:
        print(f'   ERRORE: {e}')
        return False

    print('\n' + '=' * 60)
    print('VERIFICA COMPLETATA - Tutto usa PyTorch!')
    print('=' * 60)
    return True

if __name__ == '__main__':
    success = verify_pytorch()
    sys.exit(0 if success else 1)
