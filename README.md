# Documentação Completa do Script de Transferência (send.py vulgo: Meduzinha)

###### ❔⁉❓Autor Desconhecido❔⁉❓: Caso seja identificado o autor editarei este arquivo pposteriormente.🤷‍♂️  

> **Disclaimer:** Eu achei este script em um grupo dentro do Telegram e aperfeiçoe o codigo a nivel Luciferiano👿🤘. 🤣😂
kkkkkkkkkkkk [Brincadeira!!!] 
Não sou o autor desse script. 😆
Eu apenas dei uma melhorada no código usando a 'Gemini PRO' 😎 Só na Vibe-Code!!!🤣😂😆
O arquivo original se encontra neste repositório com o nome: "send_ORIGINAL.py" e também está desponivel a Release zipado do mesmo.

> **Se você entende sobre como programar com Python, recomendo que você LEIA este Código que a GeminiPRO criou, você vai se SURPREENDER com o Código em Nível LUCIFERIANO👿🤘 que ela foi capaz de criar com os meus comandos.😎**

###  1. Visão Geral e Objetivo
O **send_corrigido.py** é um script de automação robusto para o Telegram, projetado para realizar a seguinte tarefa: solicitar arquivos sequencialmente a um bot de origem (informando um número de catálogo) e encaminhar as respostas recebidas para um canal de destino privado.
O script evoluiu para se tornar uma ferramenta inteligente e resiliente, incorporando mecanismos para lidar com falhas de rede, bloqueios do Telegram, erros específicos do bot e para garantir a integrabilidade das transferências através de logs detalhados e verificação de entrega.
### 2. Arquivos Essenciais
O script depende de um conjunto de arquivos para sua configuração, operação e registro. É crucial que eles estejam no mesmo diretório do script.
   -   ```send_config.json``` **(Configuração Principal)**
         -  Arquivo **JSON** onde todas as configurações do usuário são armazenadas (credenciais da API, IDs, intervalos, etc.). É o cérebro da configuração.

   -   ```arquivos_disponiveis.txt``` **(O Catálogo Mestre)** 
         - Este arquivo está disponível com o bot. O bot ```"@exemplo_bot"``` é quem disponibilizará esse arquivo ou o autor do bot ```"@exemplo_bot"```. O usuário precisa solicitar esse arquivo ou uma lista numérica ao bot ```"@exemplo_bot"```. Caso o arquivo disponibilizado tenha outro nome é necessário renomear para ```“arquivos_disponiveis.txt”``` caso contrário o script não irá funcionar.  
Este arquivo de texto contém a lista completa de TODOS os números de arquivo que o bot de origem reconhece. O script usa este arquivo como a "fonte da verdade" para saber quais números deve solicitar. Isso é essencial para a lógica anti-loop.

   -   ```progress.json```** (Controle de Progresso)**  

        - Salva o último número que foi processado com sucesso. Se o script for interrompido, ele lerá este arquivo para saber de onde deve continuar, evitando reprocessar itens já transferidos.

   -  ```transferencia_log.txt``` **(Log de Atividades)**

        - Registra cada passo da operação com data e hora: início do processamento de um item, envio do pedido, resposta do bot, sucesso, falha e a razão da falha. Essencial para auditoria e depuração.

   -  ```user_session.session``` **(Sessão do Telegram)**

        -  Arquivo gerado pelo Pyrogram após o primeiro login bem-sucedido. Ele armazena a sua sessão autenticada, evitando que você precise fazer login a cada execução. **Nunca compartilhe este arquivo**.

### 3. Instalação e Configuração

**3.1. Instalação de Dependências**
O script requer a biblioteca Pyrogram. Execute o atalho do script:  ```install_requirements.bat``` para instalar as dependências. Ou se preferir instalá-la, execute o seguinte comando no seu terminal: 

```pip install pyrogram tgcrypto```

**3.2. Configuração Inicial** (```send_config.json```)

Na primeira vez que você rodar o script, ele fará uma série de perguntas para criar o arquivo ```send_config.json```. Os campos são: 

- ```api_id``` e ```api_hash```: Suas credenciais de desenvolvedor do Telegram. Você pode obtê-las no site my.telegram.org 
- ```source_bot```: O username do bot de onde os arquivos serão solicitados (ex: ```@MeuBot```) 

- ``` target_channel```: O ID do seu canal de destino. Para canais privados, geralmente começa com ```-100....``` 

- ``` start_num``` e ```end_num```: O intervalo de números do catálogo (arquivos_disponiveis.txt) que você deseja processar nesta execução. 

- ```max_retries```: Número de vezes que o script tentará obter uma resposta do bot se ele não responder na primeira tentativa (padrão 3). 

- ```humanized```: Ativa (com ```s``` ou ```sim```) ou desativa o "modo humano", que adiciona pausas aleatórias e simula a ação de "digitando" para evitar bloqueios.


### 4. Como Executar o Script

1. Garanta que todos os arquivos necessários (```send_config.json```, ```arquivos_disponiveis.txt```, etc.) estão no mesmo diretório. 
2. Abra um terminal ou prompt de comando nesse diretório. 
3. Execute o atalho do script:  ```exec_Meduzinha.bat```. Ou se preferir execute o script com o comando: ```python send.py```.
4. O script apresentará um menu para escolher o modo de operação.

**Modos de Operação** 

- **Procedimento Padrão**: Executa a transferência para o intervalo de números definido em ```send_config.json```, pulando os que já foram feitos (conforme ```progress.json```). O Procedimento Padrão pode ser interrompido a qualquer momento e ao iniciar novamente irá retornar o funcionamento do ponto que parou. O arquivo  ```progress.json``` é responsável em registrar o ponto salvo a cada transação efetuada.

- **Varredura de Falhas**: Lê o ```transferencia_log.txt```, identifica todos os itens que falharam em execuções anteriores e tenta processá-los novamente. Esse modo de operção é bom ser acionado em uma ocasião, quando houver muitas falhas e fracasso que pode ser visualizado no arquivo de Log ```transferencia_log.txt ```. Essa Varredura de Falhas é acionado automaticamente ao finalizar o Modo de Operação: do Procedimento Padrão, fazendo uma varredura de todas as falhas comentidas e registradas no arquivo de Log ```transferencia_log.txt ```. Durante o processo de Varredura o script irá percorrer por todas as Falhas registradas no arquivo de Log ```transferencia_log.txt ```.

#### Alterando a quantidade de verificações de Falhas antes do script desistir de um número e passar para o próximo. Altere a Linha nº349 do arquivo: ```send.py``` max_verification_retries = 1 # Define o número de tentativas de verificação para n vezes. Recomendado deixar no mínimo '1' uma vez. Em '0' zero é possivel que o arquivo não seja transferido. Quanto maior for o número de tentativas, mais lento será o processamento do script e mais demoradodo será a excução do script. 

- **Identificando as Falhas**: no arquivo ```transferencia_log.txt ``` com as seguintes nomeclaturas:
  
	- ```[2025-10-06 16:37:05] [CRÍTICO] Item 11410 falhou na verificação 2 vez(es). Será ignorado``` 90% das menssagens como esta significa que é um arquivo e ele não foi transferido, quando essa mensagem mostrar que arquivo foi verificado 2 vez(es) e foi ignorado.
   
	- ```[2025-10-06 16:37:01] [11350] Bot respondeu que o arquivo não existe (ID inválido)``` 90% das menssagens como esta significa que não existe um arquivo a ser transferido e portanto no seu app Telegram irá aparecer a mensagem: ```"Desculpe, não encontrei nenhum arquivo com esse ID."```. Durante a varredura também será sinalizado no seu app do Telegram com essa mesma mensagem.

### 5. Lógica e Funcionalidades Detalhadas

#### PROCESSO 1: Detecção Inteligente de Erro do Bot 

- **Problema**: O bot pode responder que um arquivo não existe (ex: ```"Desculpe, não encontrei nenhum arquivo com esse ID."```). Se o script não entendesse isso, ele ficaria tentando repetidamente, perdendo tempo. 

- **Solução**: O script agora lê ativamente as respostas de texto do bot. Se a mensagem de erro específica for detectada, ele imediatamente marca o item como "Fracasso (Arquivo Inexistente no bot)", salva o progresso e avança para o próximo número, sem fazer mais tentativas. 

- **Detalhes Práticos do PROCESSO 1**: se o numero "11799 (exemplo de numero)" digitado no bot ```"@exemplo_bot"``` gerar essa mensagem no bot: "Desculpe, não encontrei nenhum arquivo com esse ID." Você precisa criar um método para o script reconhecer essa mensagem gerada pelo bot. Se for identificado essa mensagem o script precisa digitar o numero posterior para não entrar em um Loop.

#### PROCESSO 2: Lógica Anti-Loop com Catálogo Mestre

- **Problema**: Se o script tentasse processar uma sequência numérica (ex: 1, 2, 3, 4, 5) e os números 3 e 4 não existissem, ele ficaria preso em falhas. 

- **Solução**: O script NUNCA tenta uma sequência cega. No início, ele carrega TODOS os números válidos do ```arquivos_disponiveis.txt```. A lista de tarefas (```numbers_to_process```) é criada contendo apenas os números que existem no catálogo E estão dentro do intervalo solicitado. Se o processamento de um número falhar, o loop ```for``` simplesmente avança para o próximo número válido conhecido, pulando naturalmente os "buracos" na sequência. 

- **Detalhes Práticos do PROCESSO 2**: faça com que o script identifique que está em um Loop de Falhas continuas e se o numero do Pedido "11799 (exemplo de numero)" enviado para o bot ```"@exemplo_bot"``` não estiver na lista do arquivo: "```arquivos_disponiveis.txt```" o script deverá ler o arquivo: ```"arquivos_disponiveis.txt"``` para identificar o número posterior, se o numero estiver na lista do arquivo: ```"arquivos_disponiveis.txt"``` então deverá ser digitado como um Pedido para o bot ```"@exemplo_bot"``` e assim consecutivamente caso encontre outra Falha similar de um Loop continuo deverá realizar esse mesmo procedimento. O arquivo: ```"arquivos_disponiveis.txt"``` está em anexo pra você identificar a formatação do texto para o script fazer a leitura e identificar os números que precisam ser digitados no bot. 
	
#### Verificação Única (1 de 1) 

- **Problema**: Tentar verificar a entrega de um arquivo várias vezes pode ser demorado se a rede do Telegram estiver lenta. 

- **Solução**: A lógica foi ajustada para fazer apenas uma tentativa de verificação. Após enviar o arquivo, o script espera 5 segundos, verifica uma vez se o arquivo apareceu no canal de destino. Se não aparecer, ele registra a falha como "Falha na verificação... Tentativa 1/1" e segue em frente.
	
#### Tratamento de Erros de Rede e ```FloodWait``` 

- ```FloodWait```: Se o Telegram pedir para o script "ir com calma", ele captura o erro, aguarda o tempo solicitado mais uma margem de segurança, e pode até se reiniciar para garantir uma sessão limpa. 

- **Erros de Conexão**: Se a internet cair, o script pausa por 45 segundos e tenta continuar do mesmo número, sem perder o progresso.
	
### 6. Estrutura do Código (Principais Funções) 

- ```main()```: Orquestra todo o processo: carrega a configuração, pergunta o modo de operação, prepara a lista de números e inicia o cliente do Telegram. 

- ```process_numbers_wrapper()```: Gerencia o loop principal sobre a lista de números a processar. É responsável por capturar exceções globais como ```FloodWait``` ou ```KeyboardInterrupt```.

- ```process_single_number()```: É o coração da operação. Lida com o processamento de um único número, desde o envio do pedido até a verificação final da entrega. É aqui que a lógica do **PROCESSO 1** e da **Verificação Única** está implementada. 

- ```load_available_files()```: Lê o ```arquivos_disponiveis.txt``` e extrai a lista de números válidos, sendo a base para o **PROCESSO 2**.  

- **PROCESSO 1 (Detecção Inteligente de Erro)**: O script agora lê as respostas de texto do bot. Se ele encontrar a mensagem ```"Desculpe, não encontrei nenhum arquivo com esse ID."```, ele imediatamente para de tentar, marca o número como "Inexistente" e pula para o próximo número válido. 

- **PROCESSO 2 (Validação pela Lista Mestra)**: Antes de iniciar todo o ciclo de envio, o script agora opera exclusivamente com a lista de números do seu arquivo ```"arquivos_disponiveis.txt"```. Isso garante que ele nunca tente pedir um número que não esteja previamente validado na sua lista, servindo como uma camada extra de prevenção contra loops e tornando a operação mais eficiente. Ele sempre saberá qual é o próximo número correto a ser solicitado. 

- **Remoção das Tentativas de Verificação**: A verificação repetitiva de 3 tentativas foi removida. O script agora faz uma verificação única e mais robusta após o envio. Se a verificação falhar, ele registra o erro e continua, sem insistir desnecessariamente. 

## APROVEITE!!😎 
 - Licença: de Corno_MIT Se você for um Corno está livre pra usar!
