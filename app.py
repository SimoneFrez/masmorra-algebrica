import streamlit as st
import random

# Configuração inicial da página
st.set_page_config(page_title="Alea Dungeon - Matemática das Salas", page_icon="🎲", layout="wide")

# ==========================================
# INICIALIZAÇÃO DO ESTADO DA SESSÃO (SESSION STATE)
# ==========================================
if 'inicializado' not in st.session_state:
    st.session_state.inicializado = True
    st.session_state.vida = 3
    st.session_state.max_vida = 5
    st.session_state.ouro = 10  
    st.session_state.andar = 1
    st.session_state.fase_atual = "jogo"  
    
    # Efeitos de Itens Comprados (Ativam no PRÓXIMO andar)
    st.session_state.item_dobro_vida = False
    st.session_state.item_metade_inimigos = False
    st.session_state.item_adicao_ouro = False
    
    # Efeito Permanente
    st.session_state.subtracao_inimigo_permanente = 0 
    
    # Estoque Aleatório da Loja (Guardará as chaves dos 2 itens sorteados no andar)
    st.session_state.itens_sorteados_loja = []
    
    # Controle do Tabuleiro
    st.session_state.tabuleiro = []          
    st.session_state.reveladas = []  
    st.session_state.valores_ouro = []      
    st.session_state.salas_exploradas_no_andar = 0
    
    # Histórico de salas no andar atual (para cálculo real de probabilidade condicional)
    st.session_state.salas_totais_atual = {"Inimigo": 6, "Vida": 3, "Ouro": 5, "Vazia": 2}
    st.session_state.salas_visitadas_contagem = {"Inimigo": 0, "Vida": 0, "Ouro": 0, "Vazia": 0}

# Dicionário de Definição de todos os Itens Disponíveis no jogo para sorteio
DADOS_ITENS = {
    "emblema_multiplicacao": {
        "titulo": "✖️ Emblema de Multiplicação",
        "descricao": "Dobrará ($x2$) sua vida atual ao iniciar o próximo andar. Ao fim do andar, se estiver acima de 5, retorna a 5.",
        "custo": 30
    },
    "pergaminho_divisao": {
        "titulo": "➗ Pergaminho de Divisão",
        "descricao": "Dividirá por 2 ($÷2$) a quantidade ativa de inimigos no próximo andar, trancando 3 salas de perigo antes de começar.",
        "custo": 40
    },
    "amuleto_subtracao": {
        "titulo": "➖ Amuleto de Subtração",
        "descricao": "Subtrai de forma permanente ($-1$) uma sala de inimigo da distribuição base do jogo, trocando-a por uma vazia.",
        "custo": 35
    },
    "anel_adicao": {
        "titulo": "➕ Anel de Adição",
        "descricao": "Soma $+10$ moedas de ouro fixas adicionais a qualquer recompensa de ouro coletada nas salas do próximo andar.",
        "custo": 20
    }
}

# ==========================================
# FUNÇÕES DE LÓGICA DO JOGO
# ==========================================

def sortear_estoque_loja():
    """Sorteia exatamente 2 chaves de itens da lista global para compor a loja do turno."""
    todas_chaves = list(DADOS_ITENS.keys())
    st.session_state.itens_sorteados_loja = random.sample(todas_chaves, 2)

def aplicar_efeitos_pos_andar():
    """Aplica penalidades/normalizações de fim de andar antes de ir para a loja."""
    if st.session_state.vida > 5:
        st.session_state.vida = 5
    
    # Limpa modificadores temporários antigos
    st.session_state.item_dobro_vida = False
    st.session_state.item_metade_inimigos = False
    st.session_state.item_adicao_ouro = False

def gerar_novo_andar():
    """Gera uma nova distribuição aleatória de salas considerando os itens comprados."""
    qtd_inimigos = 6 - st.session_state.subtracao_inimigo_permanente
    qtd_vazias = 2 + st.session_state.subtracao_inimigo_permanente
    
    st.session_state.salas_totais_atual = {
        "Inimigo": qtd_inimigos, "Vida": 3, "Ouro": 5, "Vazia": qtd_vazias
    }
    
    salas = (["Inimigo"] * qtd_inimigos) + (["Vida"] * 3) + (["Ouro"] * 5) + (["Vazia"] * qtd_vazias)
    random.shuffle(salas)
    
    st.session_state.tabuleiro = [salas[i:i+4] for i in range(0, 16, 4)]
    st.session_state.reveladas = [[False] * 4 for _ in range(4)]
    
    bonus_ouro = 10 if st.session_state.item_adicao_ouro else 0
    st.session_state.valores_ouro = [[random.randint(5, 15) + bonus_ouro for _ in range(4)] for _ in range(4)]
    
    st.session_state.salas_exploradas_no_andar = 0
    st.session_state.salas_visitadas_contagem = {"Inimigo": 0, "Vida": 0, "Ouro": 0, "Vazia": 0}
    
    if st.session_state.item_dobro_vida:
        st.session_state.vida = st.session_state.vida * 2
        st.toast("⚡ Emblema Ativado: Sua vida foi multiplicada por 2!")
        
    if st.session_state.item_metade_inimigos:
        inimigos_bloqueados = 0
        coords = [(r, c) for r in range(4) for c in range(4)]
        random.shuffle(coords)
        for r, c in coords:
            if st.session_state.tabuleiro[r][c] == "Inimigo" and inimigos_bloqueados < 3:
                st.session_state.reveladas[r][c] = True 
                st.session_state.salas_visitadas_contagem["Inimigo"] += 1
                inimigos_bloqueados += 1
        st.toast("🛡️ Pergaminho Ativado: 3 salas de Inimigos foram divididas/bloqueadas!")

def processar_visita_sala(r, c):
    st.session_state.reveladas[r][c] = True
    st.session_state.custom_index = (r, c)
    st.session_state.salas_exploradas_no_andar += 1
    
    tipo = st.session_state.tabuleiro[r][c]
    st.session_state.salas_visitadas_contagem[tipo] += 1
    
    if tipo == "Inimigo":
        st.session_state.vida -= 1
        if st.session_state.vida <= 0:
            st.session_state.fase_atual = "game_over"
    elif tipo == "Vida":
        limite = 10 if st.session_state.item_dobro_vida else st.session_state.max_vida
        if st.session_state.vida < limite:
            st.session_state.vida += 1
    elif tipo == "Ouro":
        st.session_state.ouro += st.session_state.valores_ouro[r][c]

def disparar_roleta_na_linha(linha):
    salas_disponiveis = [c for c in range(4) if not st.session_state.reveladas[linha][c]]
    if salas_disponiveis:
        coluna_sorteada = random.choice(salas_disponiveis)
        processar_visita_sala(linha, coluna_sorteada)
        st.toast(f"🎲 Sorteado: Sala {linha + 1}x{coluna_sorteada + 1}!")
    else:
        st.toast("⚠️ Todas as salas desta linha já foram esgotadas!")

def reiniciar_jogo():
    st.session_state.vida = 3
    st.session_state.ouro = 10
    st.session_state.andar = 1
    st.session_state.fase_atual = "jogo"
    st.session_state.subtracao_inimigo_permanente = 0
    aplicar_efeitos_pos_andar()
    gerar_novo_andar()

if not st.session_state.tabuleiro:
    gerar_novo_andar()


# ==========================================
# BARRA LATERAL (SIDEBAR)
# ==========================================
with st.sidebar:
    st.title("🛡️ Status do Herói")
    st.markdown(f"### **Andar Atual:** `{st.session_state.andar}`")
    
    exibir_vida = st.session_state.vida
    coracoes = "❤️" * exibir_vida if exibir_vida <= 5 else "❤️" * 5 + f" (+{exibir_vida-5})"
    st.markdown(f"### **Vida:** {coracoes} ({st.session_state.vida})")
    st.markdown(f"### **Ouro:** 🪙 `{st.session_state.ouro}`")
    st.markdown(f"### **Salas Exploradas:** 📦 `{st.session_state.salas_exploradas_no_andar} / 5`")
    
    st.markdown("---")
    
    if st.session_state.item_dobro_vida or st.session_state.item_metade_inimigos or st.session_state.item_adicao_ouro or st.session_state.subtracao_inimigo_permanente > 0:
        st.markdown("🔹 **Modificadores Ativos:**")
        if st.session_state.item_dobro_vida: st.caption("• Vida Atual: $x2$ (Temporário)")
        if st.session_state.item_metade_inimigos: st.caption("• Salas de Inimigo: $÷2$ (Bloqueadas)")
        if st.session_state.item_adicao_ouro: st.caption("• Recompensa de Ouro: $+10$ fixos")
        if st.session_state.subtracao_inimigo_permanente > 0: st.caption(f"• Inimigos Base: $-{st.session_state.subtracao_inimigo_permanente}$ (Permanente)")
        st.markdown("---")

    if st.session_state.fase_atual == "jogo":
        st.write("⚡ **Escolha uma linha para sortear:**")
        for idx in range(4):
            salas_vivas_na_linha = [c for c in range(4) if not st.session_state.reveladas[idx][c]]
            linha_esgotada = len(salas_vivas_na_linha) == 0
            
            if st.button(f"🎰 Entrar na Linha {idx + 1}", key=f"btn_linha_{idx}", disabled=linha_esgotada, use_container_width=True):
                disparar_roleta_na_linha(idx)
                st.rerun()
                
        st.markdown("---")
        
    if st.button("🔄 Reiniciar Jogo", use_container_width=True):
        reiniciar_jogo()
        st.rerun()


# ==========================================
# TELA 1: GAME OVER
# ==========================================
if st.session_state.fase_atual == "game_over":
    st.title("💀 Fim de Jogo!")
    st.error(f"Sua vida chegou a 0 no andar {st.session_state.andar}.")
    if st.button("Tentar Novamente ⚔️", type="primary", use_container_width=True):
        reiniciar_jogo()
        st.rerun()

# ==========================================
# TELA 2: LOJA DE OPERAÇÕES (SORTEIO DE 2 ITENS)
# ==========================================
elif st.session_state.fase_atual == "loja":
    st.title("🛒 Mercador Matemático - Estoque Rotativo")
    st.markdown("O mercador oferece apenas **dois artefatos aleatórios** a cada andar. Escolha com sabedoria!")
    
    # Renderiza dinamicamente as duas colunas baseado no estoque salvo na sessão
    col_loja1, col_loja2 = st.columns(2)
    colunas_referencia = [col_loja1, col_loja2]
    
    for i, chave_item in enumerate(st.session_state.itens_sorteados_loja):
        dados = DADOS_ITENS[chave_item]
        with colunas_referencia[i]:
            st.subheader(dados["titulo"])
            st.write(dados["descricao"])
            st.info(f"Custo: 🪙 {dados['custo']} Moedas")
            
            # Validações individuais de compra por item
            botao_desativado = st.session_state.ouro < dados["custo"]
            if chave_item == "emblema_multiplicacao" and st.session_state.item_dobro_vida: botao_desativado = True
            if chave_item == "pergaminho_divisao" and st.session_state.item_metade_inimigos: botao_desativado = True
            if chave_item == "anel_adicao" and st.session_state.item_adicao_ouro: botao_desativado = True
            if chave_item == "amuleto_subtracao" and st.session_state.subtracao_inimigo_permanente >= 2: botao_desativado = True
            
            if st.button(f"Adquirir {dados['titulo']}", key=f"loja_buy_{chave_item}", disabled=botao_desativado, use_container_width=True):
                st.session_state.ouro -= dados["custo"]
                
                # Aplica ativação da flag correta
                if chave_item == "emblema_multiplicacao": st.session_state.item_dobro_vida = True
                elif chave_item == "pergaminho_divisao": st.session_state.item_metade_inimigos = True
                elif chave_item == "anel_adicao": st.session_state.item_adicao_ouro = True
                elif chave_item == "amuleto_subtracao": st.session_state.subtracao_inimigo_permanente += 1
                
                st.success("Adquirido com sucesso!")
                st.rerun()
                
    st.markdown("---")
    if st.button("Sair da Loja e Aplicar Modificadores no Próximo Andar ➡️", type="primary", use_container_width=True):
        st.session_state.andar += 1
        gerar_novo_andar()
        st.session_state.fase_atual = "jogo"
        st.rerun()

# ==========================================
# TELA 3: TELA PRINCIPAL DO JOGO
# ==========================================
else:
    st.title("🎲 Alea Dungeon - Sorteio de Linha")
    st.markdown("Use os comandos da **barra lateral esquerda** para escolher qual linha deseja roletar.")
    
    # Painel de Probabilidade Condicional
    st.subheader("📊 Painel de Análise Matemática (Salas Restantes Não Visitadas)")
    salas_visitadas_totais = sum(st.session_state.salas_visitadas_contagem.values())
    salas_restantes_totais = 16 - salas_visitadas_totais
    
    cols_prob = st.columns(4)
    tipos_salas_chaves = [("Inimigo", "⚔️ Inimigo"), ("Vida", "❤️ Vida"), ("Ouro", "🪙 Ouro"), ("Vazia", "🛡️ Vazia")]
    
    for i, (chave, nome_exibicao) in enumerate(tipos_salas_chaves):
        restantes = st.session_state.salas_totais_atual[chave] - st.session_state.salas_visitadas_contagem[chave]
        probabilidade = (restantes / salas_restantes_totais) * 100 if salas_restantes_totais > 0 else 0
        with cols_prob[i]:
            st.metric(label=f"Chance de sortear {nome_exibicao}", value=f"{probabilidade:.1f}%", delta=f"{restantes} no mapa")
            
    st.markdown("---")

    # Renderização do Tabuleiro
    st.markdown("### 🏰 A Masmorra (Mapa Fechado)")
    for r in range(4):
        cols_salas = st.columns(4)
        for c in range(4):
            esta_visitada = st.session_state.reveladas[r][c]
            tipo_sala = st.session_state.tabuleiro[r][c]
            
            if tipo_sala == "Inimigo": label = f"⚔️ Inimigo (Linha {r+1})"
            elif tipo_sala == "Vida": label = f"❤️ +1 Vida (Linha {r+1})"
            elif tipo_sala == "Ouro": label = f"🪙 +{st.session_state.valores_ouro[r][c]} Ouro (Linha {r+1})"
            else: label = f"🛡️ Vazia (Linha {r+1})"
                
            cols_salas[c].button(
                label if not esta_visitada else f"🔒 BLOQUEADA ({label})", 
                key=f"sala_{r}_{c}", disabled=True, use_container_width=True
            )

    # Condição de Saída para a Loja
    st.markdown("---")
    if st.session_state.salas_exploradas_no_andar >= 5:
        st.balloons()
        if st.button("🚪 Ir para a Loja de Modificadores", type="primary", use_container_width=True):
            aplicar_efeitos_pos_andar() 
            sortear_estoque_loja() # Sorteia os 2 itens que vão aparecer rigidamente nesta visita à loja
            st.session_state.fase_atual = "loja"
            st.rerun()
    else:
        st.text(f"🔒 Explore pelo menos mais {5 - st.session_state.salas_exploradas_no_andar} sala(s) utilizando os comandos laterais para liberar a saída.")