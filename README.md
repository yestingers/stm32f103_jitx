# STM32F103 JITX 最小系统验证板

这是一个使用 [JITX](https://docs.jitx.com/en/latest/index.html) 以 Python 代码描述的 STM32F103 最小系统板项目。项目的首要目标不是立即生产产品，而是用一个足够小、容易理解的硬件设计跑通 JITX 的完整工作流：器件选择、原理连接、约束、布局、布线和设计输出。

## 硬件概况

- 主控：STM32F103C8T6，LQFP-48
- 供电：USB-C 5 V 输入，仅作电源接口
- 稳压：XC6206P332MR-G，输出 3.3 V
- 调试：5 针 SWD 接口，依次为 SWCLK、SWDIO、GND、NRST、3V3
- 启动：BOOT0 下拉，默认从用户 Flash 启动
- 去耦：每组数字电源配有 100 nF 去耦，VDDA 配有 100 nF 与 1 µF 去耦
- PCB：38 mm × 28 mm、圆角矩形、概念性双层板
- 时钟：当前使用 MCU 内部时钟，不安装外部晶振

为保持设计精简，本项目暂不包含 LED、按键、UART、GPIO 扩展排针和 USB 数据功能。

## 设计特点

布局、网络、主要布线、覆铜和制造约束均尽量在 [`stm32f103/main.py`](stm32f103/main.py) 中显式描述，以便设计能够重复生成和审查。

当前代码包括：

- 明确命名的 `VBUS_5V`、`VDD_3V3`、`GND`、SWD 和启动网络
- USB-C CC1/CC2 独立下拉配置
- MCU 数字与模拟电源去耦
- 代码定义的器件放置和双层接地覆铜
- 使用显式连接点构造的电源布线树，避免支路无意重叠
- 面向学习验证板的线宽、间距和网络约束

## 环境要求

- Python 3.12 或更高版本
- JITX 4.2.x
- JITX VS Code 扩展及可用的 JITX 后端

依赖版本记录在 [`pyproject.toml`](pyproject.toml) 中。

## 运行设计

1. 克隆仓库并用 VS Code 打开项目。
2. 按 JITX 扩展提示创建或同步项目虚拟环境。
3. 启动 JITX 后端。
4. 在 VS Code 的“运行和调试”中选择 `Run stm32f103.main.STM32F103MinimumSystem`，或使用 JITX 提供的构建任务。

核心设计入口为：

```text
stm32f103.main.STM32F103MinimumSystem
```

JITX 生成的 `designs/`、本地零件缓存和自动下载的 3D 模型不纳入版本控制，可在本地构建时重新生成。

## 项目结构

```text
.
├── stm32f103/
│   ├── __init__.py
│   └── main.py          # 电路、PCB、约束、布局与布线
├── .vscode/             # JITX 构建和调试配置
├── pyproject.toml       # Python 与 JITX 依赖
└── README.md
```

## 当前状态与限制

本项目目前是 JITX 技术路线验证和 PCB 学习项目，不是可直接投产的参考设计。原理连接和代码构建已经过阶段性检查，但在任何实物制造前仍需完成：

- 使用目标板厂真实叠层和制造规则重新执行 DRC
- 复核所有封装、器件方向、极性和可采购性
- 完成布局与布线的最终视觉检查
- 复核 USB 输入保护、ESD、过流保护和实际使用场景
- 审查 Gerber、钻孔、坐标、BOM 等制造输出

不要仅凭当前仓库内容直接下单生产。

## 参考资料

- [JITX 官方文档](https://docs.jitx.com/en/latest/index.html)
- [STM32F103C8 产品页面](https://www.st.com/en/microcontrollers-microprocessors/stm32f103c8.html)
- [STM32F10xxx 硬件开发入门指南 AN2586](https://www.st.com/resource/en/application_note/cd00164185-getting-started-with-stm32f10xxx-hardware-development-stmicroelectronics.pdf)

## 许可证

本仓库目前未附加开源许可证。未获得明确许可前，请不要将代码用于再发布或商业用途。
