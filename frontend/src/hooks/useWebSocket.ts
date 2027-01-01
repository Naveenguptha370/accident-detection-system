import { useEffect, useRef, useState } from 'react';
import { WS_BASE } from '../services/api';

export interface WsMessage {
  channel: string;
  type: string;
  timestamp?: string;
  data?: Record<string, unknown>;
}

export function useWebSocket(channel: 'monitoring' | 'alerts' | 'incidents', onMessage?: (msg: WsMessage) => void) {
  const [connected, setConnected] = useState(false);
  const [lastMessage, setLastMessage] = useState<WsMessage | null>(null);
  const callbackRef = useRef(onMessage);
  callbackRef.current = onMessage;

  useEffect(() => {
    let ws: WebSocket | null = null;
    try {
      ws = new WebSocket(`${WS_BASE}/ws/${channel}`);
      ws.onopen = () => setConnected(true);
      ws.onclose = () => setConnected(false);
      ws.onerror = () => setConnected(false);
      ws.onmessage = (event) => {
        try {
          const parsed: WsMessage = JSON.parse(event.data);
          setLastMessage(parsed);
          callbackRef.current?.(parsed);
        } catch {
          // Ignore malformed message
        }
      };
    } catch {
      setConnected(false);
    }
    return () => {
      ws?.close();
    };
  }, [channel]);

  return { connected, lastMessage };
}
