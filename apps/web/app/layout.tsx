import type { Metadata, Viewport } from "next";
import "./globals.css";
export const metadata: Metadata = {title:"H2T Smart Garden",description:"Chăm cây an tâm, ở bất cứ đâu.",manifest:"/manifest.webmanifest"};
export const viewport: Viewport = {themeColor:"#183f32",width:"device-width",initialScale:1};
export default function RootLayout({children}:{children:React.ReactNode}) {return <html lang="vi"><body>{children}</body></html>}
