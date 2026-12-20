"use client";
import {useEffect,useRef,useState} from "react";
import {createPortal} from "react-dom";
import {AlertCircle,CheckCircle2,Info,X} from "lucide-react";
import type {ReactNode} from "react";
export type ToastTone="success"|"error"|"info";
export function Toast({message,tone="info",onClose,action}:{message?:string;tone?:ToastTone;onClose:()=>void;action?:ReactNode}){
 const close=useRef(onClose);close.current=onClose;
 const [mounted,setMounted]=useState(false),[hovered,setHovered]=useState(false),[focused,setFocused]=useState(false);
 useEffect(()=>setMounted(true),[]);
 useEffect(()=>{if(!message||hovered||focused)return;const timer=window.setTimeout(()=>close.current(),tone==="error"?7000:4500);return()=>window.clearTimeout(timer)},[message,tone,hovered,focused]);
 if(!message||!mounted)return null;
 const Icon=tone==="success"?CheckCircle2:tone==="error"?AlertCircle:Info;
 return createPortal(<div className={`h2t-toast h2t-toast-${tone}`} role={tone==="error"?"alert":"status"} aria-live={tone==="error"?"assertive":"polite"} aria-atomic="true" onMouseEnter={()=>setHovered(true)} onMouseLeave={()=>setHovered(false)} onFocusCapture={()=>setFocused(true)} onBlurCapture={e=>{if(!e.currentTarget.contains(e.relatedTarget))setFocused(false)}}><Icon size={20} aria-hidden="true"/><span>{message}</span>{action}<button type="button" className="h2t-toast-close" onClick={onClose} aria-label="Đóng thông báo"><X size={18}/></button></div>,document.body);
}
