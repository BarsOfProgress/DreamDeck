// Only status and the request to open the local dialog cross the inspector socket.
function phoenixAccount(socket, context, action) {
 const bar = document.createElement('div')
 bar.style.cssText = 'display:flex;align-items:center;gap:12px;padding:10px;font:14px system-ui'
 const label = document.createElement('span')
 const button = document.createElement('button')
 button.type = 'button'
 button.textContent = 'Authorise'
 button.style.cssText = 'margin-left:auto;padding:6px 12px;min-height:32px;height:auto;background:#4752c4;color:white;border:none;border-radius:6px;cursor:pointer'
 bar.append(label, button)
 document.body.prepend(bar)
 function send(account) {
  if (socket.readyState === 1) socket.send(JSON.stringify({event:'sendToPlugin',context,action,payload:{account}}))
 }
 button.onclick = () => send('authorise')
 socket.addEventListener('message', event => {
  const data = JSON.parse(event.data).payload
  if (!data?.accountStatus) return
  label.textContent = data.accountStatus
  button.style.display = data.connected ? 'none' : ''
  button.disabled = data.pending
 })
 const poll = () => send('status')
 new IntersectionObserver(([entry]) => {
  clearInterval(bar.timer)
  if (entry.isIntersecting) {
   poll()
   bar.timer = setInterval(poll, 3000)
  }
 }).observe(bar)
 socket.addEventListener('close', () => clearInterval(bar.timer))
 poll()
}
