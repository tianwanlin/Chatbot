"use client"
import { TbSend2 } from "react-icons/tb";

type Props = {
  value: string;
  onChange: (v: string) => void;
  onSend: () => void;
};


export default function ChatInput({ value, onChange, onSend }: Props) {

  const models = ["gpt-4o", "gpt-4o-mini"];

  async function setModel(model: string) {
    try {
      await fetch("/api/setmodel", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        model: model
      }),
    });
    } catch (err) {
      console.error("Failed to set model:", err);
    }    
  }

  return (
    <div className="flex gap-2">
      <div className="flex flex-1 bg-white border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-200">
        <select 
          className="px-4 py-2"
          onChange={(e) => setModel(e.target.value)}
        >
          {models.map((model) => (
            <option key={model} value={model}>
              {model}
            </option>
          ))}
        </select>
        <input
          className="flex-1 px-4 py-2 border-l border-gray-300 ml-2"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && onSend()}
          placeholder="Type your question..."
        />
      </div>
      <button
        onClick={onSend}
        className="bg-blue-600 text-white px-5 py-2 rounded-lg hover:bg-blue-700"
      >
        <TbSend2 />
      </button>
    </div>
  );
}
