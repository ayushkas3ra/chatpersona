import './MessageBubble.css'

export default function MessageBubble({ message }) {
  return (
    <article className={`message ${message.role}`}>
      <p>{message.content}</p>
    </article>
  )
}
