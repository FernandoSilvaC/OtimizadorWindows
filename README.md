# 🛠️ WinRepair Pro (NoobOptimizer Pro 7.5)

**WinRepair Pro** é uma ferramenta de otimização e reparo de sistema desenvolvida exclusivamente para **Microsoft Windows**. Com uma interface moderna e intuitiva baseada em PyQt5, o aplicativo permite monitorar o hardware em tempo real e executar manutenções críticas com apenas um clique.

---

## 🚀 Funcionalidades Principais

### 📊 Monitoramento em Tempo Real
- **CPU**: Uso percentual, frequência e temperatura.
- **RAM**: Monitoramento de consumo e disponibilidade.
- **Disco**: Acompanhamento de espaço livre na unidade do sistema.
- **GPU**: Carga de processamento, temperatura e uso de VRAM (suporte para NVIDIA e AMD).

### 🔧 Ferramentas de Sistema
- **Reparo de Imagem (DISM)**: Corrige corrupções profundas no Windows.
- **SFC Scan**: Verifica e restaura arquivos de sistema ausentes ou danificados.
- **WMI Repair**: Recompila o repositório WMI para corrigir erros de diagnóstico.
- **Backup Seguro**: Criação rápida de Pontos de Restauração antes de ações críticas.

### 🌐 Otimização de Rede
- **SpeedTest Integrado**: Teste de latência (Ping), Download e Upload.
- **Reset Network**: Redefine TCP/IP e Winsock para resolver problemas de conexão.
- **DNS Flush**: Limpa o cache DNS para melhorar a navegação.

### 🧹 Limpeza Profunda
- **Arquivos Temporários**: Limpeza de pastas `%TEMP%` do usuário e do sistema.
- **Lixeira**: Esvaziamento seguro da lixeira nativa.
- **Prefetch**: Otimização do tempo de inicialização de aplicativos.

---

## 💻 Requisitos do Sistema

- **Sistemas Operacionais**: Windows 10 ou Windows 11.
- **Python**: Versão 3.8 ou superior.

---

## 🛠️ Instalação

1. Clone ou baixe este repositório.
2. Navegue até a pasta do projeto e instale as dependências necessárias:

```bash
pip install -r requirements.txt
```

As principais bibliotecas utilizadas são:
- `PyQt5`: Interface Gráfica.
- `psutil`: Monitoramento de hardware.
- `qtawesome`: Ícones modernos.
- `GPUtil`: Estatísticas de GPU.

---

## 📖 Como Usar

Para iniciar o aplicativo, execute o arquivo principal:

```bash
python app_final.py
```

> [!IMPORTANT]
> A maioria das funções de reparo e limpeza exige privilégios de **Administrador**. Certifique-se de executar o terminal ou o VS Code como administrador.

---

## 📦 Compilação (.exe)

Se desejar gerar um executável autônomo para Windows, você pode usar o PyInstaller com o arquivo `.spec` já fornecido:

```bash
pyinstaller WinRepairPro.spec
```

---

## ⚖️ Licença e Termos de Uso

Este software é fornecido sob os seguintes termos:

1. **Gratuito (Free)**: Este projeto é totalmente gratuito para uso e estudo.
2. **Fins Educacionais**: O sistema foi desenvolvido primariamente para fins de estudo e aprendizado.
3. **Sem Garantias**: O software **não foi testado com profundidade**. Embora o sistema seja projetado para ser seguro, não há garantias de funcionamento perfeito em todos os cenários.
4. **Uso por Conta e Risco**: O uso de qualquer ferramenta de reparo ou limpeza aqui contida é de inteira responsabilidade do usuário. O desenvolvedor não se responsabiliza por eventuais danos ou instabilidades no sistema operacional.

---
*Este é um projeto de código aberto para fins de aprendizado.*
