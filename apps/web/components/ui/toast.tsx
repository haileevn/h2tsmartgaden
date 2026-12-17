"use client";
import {useEffect} from "react";
import {AlertCircle,CheckCircle2,Info,X} from "lucide-react";
import type {ReactNode} from "react";
export type ToastTone="success"|"error"|"info";
export function Toast({message,tone="info",onClose,action}:{message?:string;tone?:ToastTone;onClose:()=>void;action?:ReactNode}){
 useEffect(()=>{if(!message)return;const timer=window.setTimeout(onClose,tone==="error"?7000:4500);return()=>window.clearTimeout(timer)},[message,tone,onClose]);
 if(!message)return null;
 const Icon=tone==="success"?CheckCircle2:tone==="error"?AlertCircle:Info;
 return <div className={`h2t-toast h2t-toast-${tone}`} role={tone==="error"?"alert":"status"} aria-live="polite"><Icon size={18}/><span>{message}</span>{action}<button className="h2t-toast-close" onClick={onClose} aria-label="Đóng thông báo"><X size={16}/></button></div>;
}
