"use client";
import Link from "next/link";
import {ArrowUpRight, ClipboardList, Cpu, House, LayoutDashboard, Settings2, ShieldCheck, Sprout, Usb, Wifi} from "lucide-react";

const features = [
  {name:"Tổng quan", description:"Độ ẩm và hoạt động hôm nay", Icon:LayoutDashboard},
  {name:"Nhà & khu vực", description:"Sắp xếp không gian trồng cây", Icon:House},
  {name:"Cây trồng", description:"Theo dõi từng chậu cây", Icon:Sprout},
  {name:"Thiết bị", description:"Kết nối và trạng thái thiết bị", Icon:Cpu},
  {name:"Công việc", description:"Duyệt tưới và chăm sóc cây", Icon:ClipboardList},
];

export function GardenFeatures({onSelect}:{onSelect:(tab:string)=>void}) {
  return <section aria-label="Chức năng khu vườn" className="feature-grid">
    {features.map(({name,description,Icon})=><button className="feature-card" aria-label={`Mở chức năng ${name}`} key={name} onClick={()=>onSelect(name)}>
      <span className="feature-icon"><Icon size={22}/></span><span><strong>{name}</strong><small>{description}</small></span><ArrowUpRight className="feature-arrow" size={17}/>
    </button>)}
  </section>;
}

export function AdminDeviceTools({isAdmin}:{isAdmin:boolean}) {
  if(!isAdmin)return null;
  return <section className="admin-device-tools" aria-label="Công cụ quản trị thiết bị">
    <div className="section-heading"><div><p className="eyebrow">QUẢN TRỊ NỀN TẢNG</p><h2>Công cụ thiết bị</h2></div><ShieldCheck size={23}/></div>
    <div className="feature-grid admin-tools-grid">
      {[
        {href:"/setup",name:"Cấu hình thiết bị",description:"Wi-Fi, hiệu chuẩn và cấu hình tưới qua USB",Icon:Wifi},
        {href:"/flash",name:"Nạp firmware",description:"Chọn board và nạp gói firmware qua USB",Icon:Usb},
        {href:"/firmware",name:"Firmware Studio",description:"Quản lý profile và nội dung OLED",Icon:Settings2},{href:"/platform",name:"Quản trị nền tảng",description:"Tài khoản, quyền truy cập và gói dịch vụ",Icon:ShieldCheck},
      ].map(({href,name,description,Icon})=><Link href={href} className="feature-card" key={href}><span className="feature-icon"><Icon size={22}/></span><span><strong>{name}</strong><small>{description}</small></span><ArrowUpRight className="feature-arrow" size={17}/></Link>)}
    </div>
  </section>;
}
