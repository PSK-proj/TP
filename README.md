# TP Lab

Aplikacja webowa do ćwiczeń bezpieczeństwa i testowania narzędzi ofensywnych w kontrolowanym środowisku.

## Wymagania

- Docker Desktop lub Docker Engine
- Docker Compose v2 (`docker compose`)

## Szybki start

### Windows (PowerShell)

```powershell
powershell -ExecutionPolicy Bypass -File scripts/dev-up.ps1 -Build
```

Aplikacja będzie dostępna pod adresem `http://localhost:8080`.

### Linux (bash)

```bash
bash scripts/dev-up.sh --build
```

## Zatrzymanie środowiska

### Windows (PowerShell)

```powershell
powershell -ExecutionPolicy Bypass -File scripts/dev-down.ps1
```

### Linux (bash)

```bash
bash scripts/dev-down.sh
```

## Reset danych do stanu deterministycznego

### Windows (PowerShell)

```powershell
powershell -ExecutionPolicy Bypass -File scripts/reset-lab.ps1
```

Opcjonalnie bez przebudowy obrazów:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/reset-lab.ps1 -NoBuild
```

### Linux (bash)

```bash
bash scripts/reset-lab.sh
```

Opcjonalnie bez przebudowy obrazów:

```bash
bash scripts/reset-lab.sh --no-build
```

## Smoke testy podatności

### Windows (PowerShell)

```powershell
powershell -ExecutionPolicy Bypass -File scripts/smoke-tests.ps1
```

### Linux (bash)

```bash
bash scripts/smoke-tests.sh
```

## Testy i pokrycie

### Windows (PowerShell)

```powershell
powershell -ExecutionPolicy Bypass -File scripts/test-coverage.ps1
```

### Linux (bash)

```bash
bash scripts/test-coverage.sh
```

## Pełna weryfikacja jednym poleceniem

Skrypt wykonuje kolejno:

1. reset środowiska i seed danych,
2. smoke testy 8 podatności,
3. testy automatyczne z raportem pokrycia.

### Windows (PowerShell)

```powershell
powershell -ExecutionPolicy Bypass -File scripts/verify.ps1
```

Wersja bez przebudowy obrazów:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/verify.ps1 -NoBuild
```

### Linux (bash)

```bash
bash scripts/verify.sh
```

Wersja bez przebudowy obrazów:

```bash
bash scripts/verify.sh --no-build
```
