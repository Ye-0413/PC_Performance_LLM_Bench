## SystemTest LLM Benchmark

This project benchmarks one or more LLMs (Hugging Face or Ollama backends) on:
- Fixed scripted text conversations
- Fixed image-based prompts (for multimodal models)

Metrics captured per model include latency, tokens per second, and aggregate statistics. Results are written to JSON files.

### Supported Backends

- **Hugging Face Transformers**: Direct model loading from Hugging Face Hub (default)
- **Ollama**: Optimized runtime with quantized models (faster on CPU, supports GPU acceleration)

### Setup

1. Install conda (Miniconda or Anaconda).
2. Create the environment:

```bash
conda env create -f environment.yml
conda activate systemtest_llm
```

3. Configure your Hugging Face token (do **not** commit it):

```bash
export HF_TOKEN=your_huggingface_token_here
```

### Running Benchmarks

Run all models and scenarios (text + image, where supported):

```bash
python -m src.benchmark --models all
```

Run only Ollama models:

```bash
python -m src.benchmark --models all --ollama-only
```

Run specific models:

```bash
python -m src.benchmark --models tinyllama_ollama,qwen2_5_7b_ollama
```

Additional CLI options:
- `--text-only`: Run only text scenarios
- `--image-only`: Run only image scenarios
- `--ollama-only`: Run only models with Ollama backend
- `--resume-from <path>`: Resume from a previous benchmark JSON file
- `--output <path>`: Specify custom output JSON path

### Using Ollama Backend

Ollama provides optimized, quantized models that can be significantly faster than Hugging Face Transformers, especially on CPU or when GPU acceleration is available.

#### Installation

1. **Install Ollama in WSL2** (or your Linux environment):

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

2. **Verify Ollama is running**:

```bash
ollama list
```

If this command works, Ollama service is running. The service typically auto-starts on first use.

#### Configuration

1. **Enable Ollama models** in `config/models.yaml`:

Edit the model entries you want to use with Ollama and set:
- `backend: ollama`
- `ollama_model_name: <ollama_model_name>` (e.g., `llama2`, `qwen2.5:7b`, `llama3.2:3b`)
- `enabled: true`

Example:
```yaml
- id: llama2_ollama
  backend: ollama
  ollama_model_name: llama2
  hf_repo_id: meta-llama/Llama-2-7b-chat-hf  # Reference only, not used
  task_type: text-generation
  is_multimodal: false
  max_new_tokens: 256
  temperature: 0.7
  top_p: 0.9
  enabled: true
```

2. **Pull models** (first time only):

Models will be automatically pulled during Stage 1, or you can manually pull them:

```bash
ollama pull llama2
ollama pull qwen2.5:7b
```

#### Running Benchmarks with Ollama

The benchmark framework automatically detects Ollama models and routes them to the Ollama backend:

```bash
python -m src.benchmark --models all
```

If Ollama service is not running, Ollama models will be skipped with a warning message, and Hugging Face models will continue to run normally.

#### Performance Notes

- **CPU**: Ollama's quantized models (GGUF) are typically 2-4x faster than full-precision Hugging Face models
- **GPU**: Ollama supports NVIDIA CUDA acceleration (AMD GPU support is limited)
- **Memory**: Quantized models use significantly less RAM than full-precision models

#### Troubleshooting

- **"Ollama service not available"**: Ensure Ollama is installed and running (`ollama list` should work)
- **Model not found**: Pull the model first: `ollama pull <model_name>`
- **GPU not detected**: Ollama primarily supports NVIDIA GPUs via CUDA; AMD GPU support is experimental


