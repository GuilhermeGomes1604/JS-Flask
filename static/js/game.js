const socket = io()
const canvas = document.getElementById('stage')
const ctx = canvas.getContext('2d')
const eraserCursor = document.getElementById('eraser-cursor')

const splashScreen = document.getElementById('splash-screen')
const roomSelection = document.getElementById('room-selection-container')
const gameArea = document.getElementById('game-area')
const roomErrorMsg = document.getElementById('room-error-msg')

const btnOpenCreate = document.getElementById('btn-open-create')
const btnOpenJoin = document.getElementById('btn-open-join')
const formCreate = document.getElementById('form-create-room')
const formJoin = document.getElementById('form-join-room')

const createRoomName = document.getElementById('create-room-name')
const createRoomCode = document.getElementById('create-room-code')
const btnSubmitCreate = document.getElementById('btn-submit-create')

const joinRoomCode = document.getElementById('join-room-code')
const btnSubmitJoin = document.getElementById('btn-submit-join')

const infoRoomName = document.getElementById('info-room-name')
const infoRoomCode = document.getElementById('info-room-code')

const btnTogglePlayers = document.getElementById('btn-toggle-players')
const playersList = document.getElementById('players-list')
const playersCount = document.getElementById('players-count')
const logsContainer = document.getElementById('room-logs')

const chatBox = document.getElementById('container-chat')
const chatMinBtn = document.getElementById('chat-minimizar')
const chatMaxBtn = document.getElementById('chat-icone-min')
const chatMsgs = document.getElementById('chat-mensagens')
const chatIn = document.getElementById('chat-input')
const chatBtn = document.getElementById('chat-btn')

const menuBtn = document.getElementById('btn-menu')
const menuDrop = document.getElementById('menu-dropdown')
const setBtn = document.getElementById('btn-settings')
const setModal = document.getElementById('modal-settings')
const setClose = document.getElementById('fechar-settings')

const colorWheel = document.getElementById('color-wheel')
const palettes = document.querySelectorAll('.color-palette')
const brushSize = document.getElementById('brush-size')
const sizeVal = document.getElementById('size-val')
const toolBrush = document.getElementById('tool-brush')
const toolEraser = document.getElementById('tool-eraser')
const brushType = document.getElementById('brush-type')

let isDrawing = false
let currentMode = 'brush'
let currentColor = '#000000'
let currentSize = 5
let currentCap = 'round'
let currentStrokeId = null

let roomState = 'LIVRE'
let amIDrawer = false
let playersListData = []
let currentWordText = ""

const garticBar = document.createElement('div')
garticBar.id = 'gartic-bar'
garticBar.style.position = 'absolute'
garticBar.style.top = '15px'
garticBar.style.left = '50%'
garticBar.style.transform = 'translateX(-50%)'
garticBar.style.background = '#3b3530'
garticBar.style.border = '2px solid #ff8c00'
garticBar.style.padding = '12px 24px'
garticBar.style.borderRadius = '30px'
garticBar.style.color = 'white'
garticBar.style.zIndex = '999'
garticBar.style.display = 'none'
garticBar.style.gap = '20px'
garticBar.style.alignItems = 'center'
garticBar.style.fontSize = '20px'
garticBar.style.boxShadow = '0 4px 15px rgba(0,0,0,0.6)'
document.body.appendChild(garticBar)

const garticPanel = document.createElement('div')
garticPanel.id = 'gartic-panel'
garticPanel.style.position = 'absolute'
garticPanel.style.background = '#2a2522'
garticPanel.style.border = '3px solid #4da6ff'
garticPanel.style.borderRadius = '12px'
garticPanel.style.color = 'white'
garticPanel.style.zIndex = '1000'
garticPanel.style.textAlign = 'center'
garticPanel.style.boxShadow = '0 6px 25px rgba(0,0,0,0.8)'
garticPanel.style.display = 'none'
document.body.appendChild(garticPanel)

function styleGarticButton(btn, bgColor = '#ff8c00') {
    btn.style.padding = '8px 16px'
    btn.style.margin = '6px'
    btn.style.border = 'none'
    btn.style.borderRadius = '6px'
    btn.style.background = bgColor
    btn.style.color = 'white'
    btn.style.fontWeight = 'bold'
    btn.style.cursor = 'pointer'
}

function styleGarticInput(inp) {
    inp.style.padding = '8px'
    inp.style.margin = '6px'
    inp.style.borderRadius = '6px'
    inp.style.border = '1px solid #ff8c00'
    inp.style.background = '#3b3530'
    inp.style.color = 'white'
}

window.addEventListener('load', () => {
    setTimeout(() => {
        splashScreen.classList.add('fade-out')
        setTimeout(() => { roomSelection.classList.remove('escondido') }, 1000)
    }, 1000)
})

function generateDigits() {
    let code = ""
    for (let i = 0; i < 6; i++) { code += Math.floor(Math.random() * 10).toString() }
    return code
}

btnOpenCreate.addEventListener('click', () => {
    formCreate.classList.remove('escondido'); formJoin.classList.add('escondido')
    createRoomCode.value = generateDigits(); roomErrorMsg.innerText = ""
})

btnOpenJoin.addEventListener('click', () => {
    formJoin.classList.remove('escondido'); formCreate.classList.add('escondido'); roomErrorMsg.innerText = ""
})

function triggerIntroAndStartGame(roomName, roomCode) {
    roomSelection.classList.add('escondido')
    splashScreen.classList.remove('fade-out')
    infoRoomName.innerText = roomName
    infoRoomCode.innerText = roomCode
    
    setTimeout(() => {
        splashScreen.classList.add('fade-out')
        gameArea.classList.remove('escondido')
        canvas.width = window.innerWidth; canvas.height = window.innerHeight
        ctx.fillStyle = "#ffffff"; ctx.fillRect(0, 0, canvas.width, canvas.height)
        socket.emit('join_game_room', { room_code: roomCode })
    }, 1200)
}

btnSubmitCreate.addEventListener('click', () => {
    const nome = createRoomName.value.trim(); const codigo = createRoomCode.value.trim()
    if (!nome || codigo.length !== 6) { roomErrorMsg.innerText = "Preencha o nome e garanta 6 dígitos no código."; return }
    
    const formData = new FormData()
    formData.append('nome_sala', nome); formData.append('codigo_sala', codigo)
    fetch('/criar_sala_action', { method: 'POST', body: formData })
    .then(res => res.json()).then(data => {
        if (data.status === 'sucesso') { triggerIntroAndStartGame(data.nome, data.codigo) }
        else { roomErrorMsg.innerText = data.mensagem }
    })
})

btnSubmitJoin.addEventListener('click', () => {
    const codigo = joinRoomCode.value.trim()
    if (codigo.length !== 6) { roomErrorMsg.innerText = "O código precisa conter 6 dígitos."; return }
    
    const formData = new FormData(); formData.append('codigo_sala', codigo)
    fetch('/entrar_sala_action', { method: 'POST', body: formData })
    .then(res => res.json()).then(data => {
        if (data.status === 'sucesso') { triggerIntroAndStartGame(data.nome, data.codigo) }
        else { roomErrorMsg.innerText = data.mensagem }
    })
})

colorWheel.addEventListener('input', (e) => { currentColor = e.target.value; if(currentMode === 'eraser') setMode('brush') })
palettes.forEach(p => { p.addEventListener('click', () => {
    currentColor = p.getAttribute('data-color'); colorWheel.value = currentColor
    if(currentMode === 'eraser') setMode('brush')
}) })

brushSize.addEventListener('input', (e) => {
    currentSize = parseInt(e.target.value); sizeVal.innerText = `${currentSize}px`
    if(currentMode === 'eraser') { eraserCursor.style.width = currentSize + 'px'; eraserCursor.style.height = currentSize + 'px'; }
})

function setMode(mode) {
    currentMode = mode
    if(mode === 'brush') {
        toolBrush.classList.add('active'); toolEraser.classList.remove('active');
        canvas.classList.remove('eraser-mode'); eraserCursor.classList.add('escondido');
    } else {
        toolBrush.classList.remove('active'); toolEraser.classList.add('active');
        canvas.classList.add('eraser-mode');
        eraserCursor.style.width = currentSize + 'px'; eraserCursor.style.height = currentSize + 'px';
    }
}

toolBrush.addEventListener('click', () => setMode('brush'))
toolEraser.addEventListener('click', () => setMode('eraser'))
brushType.addEventListener('change', (e) => currentCap = e.target.value)

menuBtn.addEventListener('click', () => menuDrop.classList.toggle('escondido'))
setBtn.addEventListener('click', () => { setModal.classList.remove('escondido'); menuDrop.classList.add('escondido'); })
setClose.addEventListener('click', () => setModal.classList.add('escondido'))

chatMaxBtn.addEventListener('click', () => { chatBox.classList.remove('minimizado'); chatIn.focus(); })
chatMinBtn.addEventListener('click', () => { chatBox.classList.add('minimizado'); chatIn.blur(); })
document.addEventListener('mousedown', (e) => {
    if (!chatBox.contains(e.target) && !chatBox.classList.contains('minimizado')) { chatBox.classList.add('minimizado'); chatIn.blur(); }
})

function addLog(msg) {
    const div = document.createElement('div')
    div.className = 'log-msg'; div.innerText = msg
    logsContainer.appendChild(div)
    setTimeout(() => div.remove(), 4000)
}

btnTogglePlayers.addEventListener('click', () => { playersList.classList.toggle('escondido') })

socket.on('update_players', (data) => {
    playersCount.innerText = data.count
    playersList.innerHTML = ''
    playersListData = data.players
    
    const me = data.players.find(p => p.sid === socket.id)
    const iAmAdmin = me ? me.is_admin : false

    data.players.forEach(p => {
        const div = document.createElement('div')
        div.style.padding = "6px 0"; div.style.borderBottom = "1px solid #4a433d";
        div.style.display = "flex"; div.style.justifyContent = "space-between"; div.style.alignItems = "center";
        
        let playerInfo = `${p.name} (${p.score} pts)`
        if (p.is_admin) playerInfo += " 👑"
        if (p.in_match) playerInfo += " ✏️"
        
        const txt = document.createElement('span')
        txt.innerText = playerInfo
        div.appendChild(txt)

        if (iAmAdmin && p.sid !== socket.id) {
            const actions = document.createElement('div')
            if (!p.is_admin) {
                const btnPromote = document.createElement('button')
                btnPromote.innerText = "👑"
                styleGarticButton(btnPromote, '#4da6ff')
                btnPromote.onclick = () => socket.emit('promote_admin', { target_sid: p.sid })
                actions.appendChild(btnPromote)
            }
            const btnKick = document.createElement('button')
            btnKick.innerText = "❌"
            styleGarticButton(btnKick, '#ff4d4d')
            btnKick.onclick = () => socket.emit('kick_player', { target_sid: p.sid, mode: 'room' })
            actions.appendChild(btnKick)
            div.appendChild(actions)
        }
        playersList.appendChild(div)
    })
    if(playersList.lastChild) playersList.lastChild.style.borderBottom = "none"
})

socket.on('room_state_update', (data) => {
    roomState = data.state
    const me = playersListData.find(p => p.sid === socket.id)
    const iAmAdmin = me ? me.is_admin : false
    
    amIDrawer = (roomState === 'PLAYING' && data.drawer === socket.id)

    garticBar.innerHTML = ''
    garticPanel.innerHTML = ''
    garticPanel.style.display = 'none'
    garticBar.style.display = 'none'

    garticPanel.style.top = '50%'
    garticPanel.style.left = '50%'
    garticPanel.style.right = 'auto'
    garticPanel.style.transform = 'translate(-50%, -50%)'
    garticPanel.style.minWidth = '280px'
    garticPanel.style.padding = '25px'

    if (roomState === 'LIVRE') {
        garticPanel.style.display = 'block'
        
        garticPanel.style.top = '20px'
        garticPanel.style.left = 'auto'
        garticPanel.style.right = '20px'
        garticPanel.style.transform = 'none'
        garticPanel.style.minWidth = '200px'
        garticPanel.style.padding = '15px'
        
        garticPanel.innerHTML = `<h4 style="margin:0 0 10px 0;">Modo Livre</h4><p style="margin:0 0 10px 0; font-size:14px;">Votos p/ Gartic: ${data.votes_start} / ${data.total_players}</p>`
        
        const btnVote = document.createElement('button')
        btnVote.innerText = "Votar p/ Começar"
        styleGarticButton(btnVote)
        btnVote.style.fontSize = '12px'
        btnVote.onclick = () => {
            btnVote.innerText = "Votado!"
            btnVote.style.background = '#4da6ff'
            btnVote.disabled = true
            socket.emit('vote_start')
        }
        garticPanel.appendChild(btnVote)

        if (iAmAdmin) {
            const btnStart = document.createElement('button')
            btnStart.innerText = "Forçar Jogo"
            styleGarticButton(btnStart, '#4da6ff')
            btnStart.style.fontSize = '12px'
            btnStart.onclick = () => socket.emit('admin_start_match')
            garticPanel.appendChild(btnStart)
        }
    } 
    else if (roomState === 'VOTING_TIME') {
        garticPanel.style.display = 'block'
        garticPanel.innerHTML = `<h3>Votação: Tempo do Turno</h3>`
        const b1 = document.createElement('button')
        b1.innerText = "Rápido (45s)"
        styleGarticButton(b1)
        
        const b2 = document.createElement('button')
        b2.innerText = "Normal (60s)"
        styleGarticButton(b2)

        b1.onclick = () => {
            b1.innerText = "Votado (Rápido)"
            b1.style.background = '#4da6ff'
            b1.disabled = true; b2.disabled = true;
            socket.emit('vote_option', { category: 'time', option: 'Rapido' })
        }
        b2.onclick = () => {
            b2.innerText = "Votado (Normal)"
            b2.style.background = '#4da6ff'
            b1.disabled = true; b2.disabled = true;
            socket.emit('vote_option', { category: 'time', option: 'Normal' })
        }
        garticPanel.appendChild(b1)
        garticPanel.appendChild(b2)
    } 
    else if (roomState === 'VOTING_CATEGORY') {
        garticPanel.style.display = 'block'
        garticPanel.innerHTML = `<h3>Votação: Categoria</h3>`
        const cats = ["Verbos", "Gerais", "Animais", "Comidas", "Objetos", "Personalizada"]
        cats.forEach(c => {
            const b = document.createElement('button')
            b.innerText = c
            styleGarticButton(b)
            b.onclick = () => {
                b.innerText = `Votado (${c})`
                b.style.background = '#4da6ff'
                Array.from(garticPanel.querySelectorAll('button')).forEach(btn => btn.disabled = true)
                socket.emit('vote_option', { category: 'category', option: c })
            }
            garticPanel.appendChild(b)
        })
    } 
    else if (roomState === 'CUSTOM_WORDS') {
        garticPanel.style.display = 'block'
        garticPanel.innerHTML = `<h3>Palavras Personalizadas</h3>`
        
        if (iAmAdmin) {
            const nameIn = document.createElement('input')
            nameIn.placeholder = "Nome da Categoria"
            nameIn.value = data.custom_name || ""
            styleGarticInput(nameIn)
            nameIn.onchange = () => socket.emit('set_custom_name', { name: nameIn.value })
            garticPanel.appendChild(nameIn)
        } else {
            garticPanel.innerHTML += `<p>Categoria: ${data.custom_name || 'Personalizada'}</p>`
        }

        const wordIn = document.createElement('input')
        wordIn.placeholder = "Adicionar palavra"
        styleGarticInput(wordIn)
        const wordBtn = document.createElement('button')
        wordBtn.innerText = "+"
        styleGarticButton(wordBtn, '#4da6ff')
        wordBtn.onclick = () => {
            if(wordIn.value.trim()) {
                socket.emit('add_custom_word', { word: wordIn.value.trim() })
                wordIn.value = ""
            }
        }
        garticPanel.appendChild(wordIn)
        garticPanel.appendChild(wordBtn)

        const listDiv = document.createElement('div')
        listDiv.style.margin = "10px 0"; listDiv.style.maxHeight = "100px"; listDiv.style.overflowY = "auto"
        if (data.custom_words) {
            data.custom_words.forEach(w => {
                const item = document.createElement('div')
                item.innerText = w + " "
                if (iAmAdmin) {
                    const delBtn = document.createElement('button')
                    delBtn.innerText = "x"
                    styleGarticButton(delBtn, '#ff4d4d')
                    delBtn.onclick = () => socket.emit('remove_custom_word', { word: w })
                    item.appendChild(delBtn)
                }
                listDiv.appendChild(item)
            })
        }
        garticPanel.appendChild(listDiv)

        if (iAmAdmin) {
            const btnStartCustom = document.createElement('button')
            btnStartCustom.innerText = "Iniciar Jogo"
            styleGarticButton(btnStartCustom)
            btnStartCustom.onclick = () => {
                btnStartCustom.disabled = true
                socket.emit('start_custom_match')
            }
            garticPanel.appendChild(btnStartCustom)
        }
    } 
    else if (roomState === 'PLAYING') {
        garticBar.style.display = 'flex'
        
        const timerEl = document.createElement('span')
        timerEl.innerText = `⏱️ ${data.time_left}s`
        garticBar.appendChild(timerEl)

        const wordEl = document.createElement('span')
        wordEl.id = 'gartic-word-display'
        wordEl.style.fontWeight = 'bold'
        wordEl.style.letterSpacing = '2px'
        wordEl.innerText = currentWordText || "Aguardando palavra..."
        garticBar.appendChild(wordEl)

        if (amIDrawer) {
            const btnSkip = document.createElement('button')
            btnSkip.innerText = "Pular Vez"
            styleGarticButton(btnSkip, '#ff4d4d')
            btnSkip.onclick = () => socket.emit('skip_turn')
            
            const btnHint = document.createElement('button')
            btnHint.innerText = "Dar Dica"
            styleGarticButton(btnHint, '#4da6ff')
            btnHint.onclick = () => socket.emit('give_hint')
            
            garticBar.appendChild(btnSkip)
            garticBar.appendChild(btnHint)
        } else {
            const btnReport = document.createElement('button')
            btnReport.innerText = "Denunciar Desenho"
            styleGarticButton(btnReport, '#ff4d4d')
            btnReport.onclick = () => socket.emit('report_draw')
            garticBar.appendChild(btnReport)
        }
    }
})

socket.on('choose_word', (data) => {
    garticPanel.style.display = 'block'
    garticPanel.innerHTML = `<h3>Escolha uma palavra para desenhar:</h3>`
    data.choices.forEach(w => {
        const b = document.createElement('button')
        b.innerText = w
        styleGarticButton(b)
        b.onclick = () => {
            Array.from(garticPanel.querySelectorAll('button')).forEach(btn => btn.disabled = true)
            socket.emit('word_chosen', { word: w })
            garticPanel.style.display = 'none'
        }
        garticPanel.appendChild(b)
    })
})

socket.on('word_to_draw', (data) => {
    currentWordText = data.word
    const el = document.getElementById('gartic-word-display')
    if(el) el.innerText = data.word
})

socket.on('show_hint', (data) => {
    currentWordText = data.hint
    const el = document.getElementById('gartic-word-display')
    if(el) el.innerText = data.hint
})

socket.on('turn_ended', (data) => {
    currentWordText = ""
    addLog(`Turno encerrado! Palavra era: ${data.word}. Motivo: ${data.reason}`)
})

socket.on('tick', (data) => {
    const timerEl = garticBar.querySelector('span')
    if (timerEl) timerEl.innerText = `⏱️ ${data.time}s`
})

socket.on('guess_correct', (data) => {
    currentWordText = data.word
    const el = document.getElementById('gartic-word-display')
    if(el) el.innerText = data.word
})

socket.on('guess_float', (data) => {
    const p = document.createElement('p')
    p.style.margin = "4px 0"
    if (data.feedback) {
        p.innerHTML = `<strong style="color: #ffcc00;">${data.name}:</strong> ${data.text} <span style="color: #ff3333;">(${data.feedback})</span>`
    } else {
        p.innerHTML = `<strong style="color: #66ccff;">${data.name}:</strong> ${data.text}`
    }
    chatMsgs.appendChild(p); chatMsgs.scrollTop = chatMsgs.scrollHeight
})

socket.on('spectator_prompt', () => {
    addLog("A partida já está em andamento. Você entrou como espectador.")
})

socket.on('kicked_from_room', () => {
    alert("Você foi expulso da sala.")
    window.location.reload()
})

socket.on('kicked_from_match', () => {
    addLog("Você foi removido da partida atual.")
})

socket.on('user_join', (data) => addLog(`${data.name} entrou na sala`))
socket.on('user_leave', (data) => addLog(`${data.name} saiu da sala`))

socket.on('new_msg', (data) => {
    const p = document.createElement('p')
    p.style.margin = "4px 0"
    const color = data.color || "#aaa"
    p.innerHTML = `<strong style="color: ${color};">${data.name}:</strong> ${data.text}`
    chatMsgs.appendChild(p); chatMsgs.scrollTop = chatMsgs.scrollHeight
})

function sendMsg() {
    const text = chatIn.value.trim()
    if (text !== "") { socket.emit('chat_msg', { text: text }); chatIn.value = "" }
}
chatBtn.addEventListener('click', sendMsg)
chatIn.addEventListener('keypress', (e) => { if (e.key === 'Enter') sendMsg() })

function drawLine(x0, y0, x1, y1, color, size, type, mode, emitServer = false) {
    ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1)
    ctx.strokeStyle = mode === 'eraser' ? '#ffffff' : color
    ctx.lineWidth = size; ctx.lineCap = type; ctx.lineJoin = 'round'
    ctx.stroke(); ctx.closePath()

    if(emitServer) {
        const tMode = roomState === 'PLAYING' ? 'match' : 'free'
        socket.emit('draw', { x0, y0, x1, y1, color, size, type, mode, target_mode: tMode, stroke_id: currentStrokeId })
    }
}

let lastX = 0, lastY = 0

canvas.addEventListener('mousedown', (e) => {
    if (gameArea.classList.contains('escondido')) return
    if (roomState === 'PLAYING' && !amIDrawer) return
    isDrawing = true
    lastX = e.clientX; lastY = e.clientY
    currentStrokeId = Date.now().toString() + Math.random().toString(36).substr(2, 5)
})

canvas.addEventListener('mousemove', (e) => {
    if (currentMode === 'eraser') {
        eraserCursor.style.left = e.clientX + 'px'; eraserCursor.style.top = e.clientY + 'px'
    }
    if(!isDrawing || gameArea.classList.contains('escondido')) return
    if (roomState === 'PLAYING' && !amIDrawer) return
    drawLine(lastX, lastY, e.clientX, e.clientY, currentColor, currentSize, currentCap, currentMode, true)
    lastX = e.clientX; lastY = e.clientY
})

canvas.addEventListener('mouseup', () => isDrawing = false)
canvas.addEventListener('mouseenter', () => { if (currentMode === 'eraser') eraserCursor.classList.remove('escondido') })
canvas.addEventListener('mouseleave', () => { isDrawing = false; eraserCursor.classList.add('escondido') })

socket.on('server_draw', (data) => {
    if (gameArea.classList.contains('escondido')) return
    drawLine(data.x0, data.y0, data.x1, data.y1, data.color, data.size, data.type, data.mode, false)
})

socket.on('sync_history', (res) => {
    const data = res.data || []
    ctx.fillStyle = "#ffffff"; ctx.fillRect(0, 0, canvas.width, canvas.height)
    
    data.forEach(stroke => {
        if (stroke.undone) return;
        ctx.lineWidth = stroke.size; ctx.lineCap = stroke.type; ctx.lineJoin = 'round';
        ctx.strokeStyle = stroke.color || '#000000';
        
        stroke.segments.forEach(seg => {
            ctx.beginPath(); ctx.moveTo(seg.x0, seg.y0); ctx.lineTo(seg.x1, seg.y1); ctx.stroke(); ctx.closePath();
        })
    })
})

document.addEventListener('keydown', (e) => {
    if (gameArea.classList.contains('escondido')) return;
    const tMode = roomState === 'PLAYING' ? 'match' : 'free'
    if (e.ctrlKey && e.key.toLowerCase() === 'z') { e.preventDefault(); socket.emit('undo', { target_mode: tMode }) }
    if (e.ctrlKey && e.key.toLowerCase() === 'c') { e.preventDefault(); socket.emit('clear_canvas', { target_mode: tMode }) }
})

function resizeStage() {
    if (gameArea.classList.contains('escondido')) return
    canvas.width = window.innerWidth; canvas.height = window.innerHeight
    ctx.fillStyle = "#ffffff"; ctx.fillRect(0,0, canvas.width, canvas.height)
}
window.addEventListener('resize', resizeStage)

function gameLoop() { requestAnimationFrame(gameLoop) }
requestAnimationFrame(gameLoop)