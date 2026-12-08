# Platform package validation

Start with a clean BenchLM data directory or a fresh OS user. Check the SHA-256 before opening the package. The first setup downloads the llama.cpp engine and model weights, so it needs a network connection and free disk space. Subsequent inference can run offline.

| Target | Package | Install path |
| --- | --- | --- |
| Apple Silicon, macOS 15 | `BenchLM-<version>-macos-arm64.dmg` | Mount the DMG, copy BenchLM.app to Applications, and open it. The DMG also contains the optional `benchlm` CLI. Development builds use ad hoc signing. Public distribution still requires Developer ID signing and notarization. |
| Ubuntu 24.04, x86-64 | `BenchLM-<version>-linux-amd64.deb` | Run `sudo apt install ./BenchLM-<version>-linux-amd64.deb` and open BenchLM from the application menu. The package installs a GTK/WebKit desktop launcher and the `benchlm` CLI. |

Packaged macOS and Linux builds support chat, document and image inference, and HTML preview. Isolated Python execution is unavailable in these packages while the bundled sandbox worker is pending validation.

## Build and smoke test

- **Apple Silicon.** With a native Python 3.12, run `bash packaging/build_macos_dmg.sh`. Verify the checksum and mount the image. Copy the app out of the DMG before testing.
- **Ubuntu.** Install `python3-venv libpython3.12 python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-webkit2-4.1` with apt and run `bash packaging/build_linux_deb.sh`. Install the resulting package on Ubuntu 24.04.
- **Run first inference.** Use `python3 packaging/smoke_first_inference.py /path/to/benchlm --backend cpu` to exercise the installed CLI, or use the installed desktop executable with `--desktop`. The script uses a temporary data directory, installs and verifies the engine, checks the live runtime, generates text, and prints the engine, hardware, model digest, and result.
- **Validate acceleration.** Use `--backend auto` or the applicable backend, and use an existing text model with `--gguf /path/to/model.gguf` if needed. Check the engine logs for the actual backend and offloaded layers. The planned layer count in the report is an estimate.

## Verified development checkpoints

| Environment | Observed result |
| --- | --- |
| Minimal Ubuntu 24.04 image, x86-64 | The revised Debian package installed its own CA certificate dependency without apt recommendations, downloaded and verified the CPU engine, and generated `OK`. |
| Ubuntu 24.04 x86-64 in Docker on WSL2 | The installed Debian package opened a native GTK desktop window and generated an `OK` response from the pinned Qwen 2.5 0.5B test model in CPU mode. The CLI also passed first inference. |
| Ubuntu 24.04 container with RTX 5070 Ti passthrough | The installed package selected the pinned CUDA 12.8 asset and generated `OK.` with the same test model. |
| GitHub-hosted macOS 15.8.2, arm64 | The DMG mounted, the copied app passed its ad hoc signature check, and the copied CLI installed the pinned engine and generated `OK` in CPU mode. [Build artifact and first-inference report](https://github.com/bryanbans/BenchLM/actions/runs/48075847826) |
| GitHub-hosted Ubuntu 24.04 x86-64 | The package installed on a clean runner, verified the pinned llama.cpp engine, and generated `OK`. [Build artifact and first-inference report](https://github.com/bryanbans/BenchLM/actions/runs/48075847826) |
| Physical Windows 11, RTX 5070 Ti | A source run with an existing llama.cpp installation surfaced a deliberately invalid GGUF startup error. A retry with Qwen 2.5 Coder 7B at 4,096 context reached live inference and generated `OK`. |

## Physical hardware matrix

Record the OS build, GPU and driver, package checksum, engine asset, model SHA-256, first response, actual backend, and whether the desktop recovery options work. Hosted and container checkpoints establish package and API behavior. Fill the physical matrix with results from the target devices.

| Hardware | Physical run |
| --- | --- |
| Apple Silicon Mac, Metal | Pending |
| Ubuntu x86-64, CPU only | Pending |
| Ubuntu x86-64, NVIDIA CUDA | Pending |
| Ubuntu x86-64, AMD Radeon Vulkan | Pending |
| Ubuntu x86-64, Intel Arc Vulkan | Pending |
| Windows x64, NVIDIA CUDA, software targets of 8 and 12 GiB | See the [previous release benchmarks](benchmarks/8-12-gib.md). Retest the packaged setup changes on physical GPUs. |

For each physical run, open the desktop application, follow the setup wizard from engine installation through first response, and repeat with the network disconnected. For the recovery check, use a disposable BenchLM data directory and deliberately select an incompatible local engine or model. Check that the reason and logs appear, the draft survives, and a CPU retry or engine repair gets back to a live model without redownloading the existing weights.
