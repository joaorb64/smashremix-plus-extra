using System;using System.IO;using System.Collections;using System.Collections.Generic;using System.Runtime.InteropServices;using System.Windows.Forms;using System.Drawing;using System.Drawing.Imaging;using System.Web.Script.Serialization;
class GpuFrame {
 [DllImport("kernel32",CharSet=CharSet.Unicode,SetLastError=true)]static extern IntPtr LoadLibrary(string p);
 [DllImport("kernel32",CharSet=CharSet.Ansi)]static extern IntPtr GetProcAddress(IntPtr h,string n);
 [UnmanagedFunctionPointer(CallingConvention.Cdecl)]delegate void Fn();
 [UnmanagedFunctionPointer(CallingConvention.Cdecl)]delegate void GetInfo(IntPtr p);
 [UnmanagedFunctionPointer(CallingConvention.Cdecl)]delegate int Init(Info p);
 [UnmanagedFunctionPointer(CallingConvention.Cdecl)]delegate void Read(out IntPtr p,out int w,out int h);
 [StructLayout(LayoutKind.Sequential)]struct Info {public IntPtr window,status;public int reserved;public IntPtr header,ram,dmem,imem;public uint ramSize;[MarshalAs(UnmanagedType.ByValArray,SizeConst=32)]public IntPtr[] regs;public IntPtr interrupt;}
 static Fn irq=delegate{};static IntPtr dll;static T Proc<T>(string n){IntPtr p=GetProcAddress(dll,n);if(p==IntPtr.Zero)throw new Exception("Missing "+n);return(T)(object)Marshal.GetDelegateForFunctionPointer(p,typeof(T));}
 static uint U(object x){return unchecked((uint)Convert.ToInt64(x));}
 static void W(byte[] b,int a,uint v){Array.Copy(BitConverter.GetBytes(v),0,b,a,4);}
 static uint BE(byte[] b,int at){return ((uint)b[at]<<24)|((uint)b[at+1]<<16)|((uint)b[at+2]<<8)|b[at+3];} static void BWrite(byte[] b,int at,uint v){b[at]=(byte)(v>>24);b[at+1]=(byte)(v>>16);b[at+2]=(byte)(v>>8);b[at+3]=(byte)v;}
 static void Swap(byte[] b){for(int i=0;i+3<b.Length;i+=4){byte t=b[i];b[i]=b[i+3];b[i+3]=t;t=b[i+1];b[i+1]=b[i+2];b[i+2]=t;}}
 static IntPtr Buffer(byte[] b){IntPtr p=Marshal.AllocHGlobal(b.Length);Marshal.Copy(b,0,p,b.Length);return p;}
 [STAThread]static int Main(string[] a){try{
  string frame=a[1];var data=new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(File.ReadAllText(frame+".json"));
  byte[] ram=File.ReadAllBytes(frame+".ram"),header=File.ReadAllBytes(Path.Combine(Path.GetDirectoryName(frame),"header.bin"));if(ram.Length!=0x800000)throw new Exception("RAM extent");
  var video=(ArrayList)data["video"];uint framebuffer=U(video[3])&0x1FFFFFFF;
  int patches=0;for(int i=0;i<ram.Length-8;i+=8)if(ram[i]==0xDB&&ram[i+1]==6&&ram[i+2]==0&&ram[i+3]==0x3C){ram[i+4]=(byte)(framebuffer>>24);ram[i+5]=(byte)(framebuffer>>16);ram[i+6]=(byte)(framebuffer>>8);ram[i+7]=(byte)framebuffer;patches++;}
  Console.WriteLine("Native scheduler/device boundary: segmentF resolves to "+framebuffer.ToString("X8")+" patches "+patches);
  var ucodes=(ArrayList)data["ucodes"];var root=(Dictionary<string,object>)((ArrayList)data["task_roots"])[0];int ucodeIndex=U(root["kind"])==0?0:8;var code=(ArrayList)ucodes[ucodeIndex];if(U(code[0])==0)throw new Exception("Native microcode pointer is NULL");
  Console.WriteLine("Ucode "+ucodeIndex+" "+U(code[0]).ToString("X8")+" data "+U(code[1]).ToString("X8")+" root "+U(root["begin"]).ToString("X8"));
  byte[] dmem=new byte[4096];W(dmem,0xFC0,1);W(dmem,0xFC4,1);W(dmem,0xFD0,U(code[0])&0x1FFFFFFF);W(dmem,0xFD4,0x1000);W(dmem,0xFD8,U(code[1])&0x1FFFFFFF);W(dmem,0xFDC,0x800);W(dmem,0xFF0,U(root["begin"])&0x1FFFFFFF);W(dmem,0xFF4,U(root["bytes"]));
  if(a.Length>3&&a[3]!="native"){
   var provenance=new JavaScriptSerializer(){MaxJsonLength=20000000}.Deserialize<Dictionary<string,object>>(File.ReadAllText(Path.Combine(Path.GetDirectoryName(frame),"0-0-GBI-provenance.json")));
   var material=(Dictionary<string,object>)provenance["native_material_capture"];var groups=(Dictionary<string,object>)material["own_inline_command_pcs"];int changes=0;
   foreach(var group in groups.Values){bool cut=false;foreach(var address in (ArrayList)group){int at=(int)(U(address)&0x1FFFFFFF);uint w0=BE(ram,at),w1=BE(ram,at+4);
    if(a[3]=="edge"){
     if(w0==0xE2001E01&&w1==1){BWrite(ram,at+4,0);cut=true;changes++;}
     else if(w0==0xF9000000&&cut){if(w1!=0x80)throw new Exception("Unexpected blend source");BWrite(ram,at,0xE2001300);BWrite(ram,at+4,0x1000);changes++;}
     else if(w0==0xE2001E01&&w1==0&&cut){BWrite(ram,at,0xE2001300);BWrite(ram,at+4,0);changes++;}
    }else{
     if((a[3]=="nocull"||a[3]=="both")&&(w0>>24)==0xD9){BWrite(ram,at,w0&~0x600u);BWrite(ram,at+4,w1&~0x600u);changes++;}
     if((a[3]=="noalpha"||a[3]=="both")&&(w0>>24)==0xE2){int len=(int)(w0&255)+1,shift=32-(int)((w0>>8)&255)-len;if(shift==0&&len>=2){BWrite(ram,at+4,w1&~3u);changes++;}}
    }
   }}Console.WriteLine("DIAGNOSTIC ONLY "+a[3]+" owned material changes "+changes);
  }
  Swap(ram);Swap(header);IntPtr regs=Buffer(new byte[32*4]);IntPtr[] rp=new IntPtr[32];for(int i=0;i<32;i++)rp[i]=IntPtr.Add(regs,i*4);
  Action<int,uint> reg=delegate(int i,uint v){Marshal.WriteInt32(rp[i],unchecked((int)v));};
  // MI0, SP1..9, DPC10..17, VI18..31, per actual plugin API1.5.
  reg(18,0x3202);reg(19,framebuffer);reg(20,320);reg(24,525);reg(25,3093);reg(26,0x0C150C15);reg(27,0x006C02EC);reg(28,0x002501FF);reg(30,0x200);reg(31,0x400);
  Form f=new Form();f.ShowInTaskbar=false;f.StartPosition=FormStartPosition.Manual;f.Location=new Point(-32000,-32000);f.ClientSize=new Size(640,480);f.Text="Offline native frame diagnostic";
  Info info=new Info{window=f.Handle,status=IntPtr.Zero,reserved=1,header=Buffer(header),ram=Buffer(ram),dmem=Buffer(dmem),imem=Buffer(new byte[4096]),ramSize=0x800000,regs=rp,interrupt=Marshal.GetFunctionPointerForDelegate(irq)};
  dll=LoadLibrary(a[0]);if(dll==IntPtr.Zero)throw new Exception("LoadLibrary "+Marshal.GetLastWin32Error());IntPtr pi=Marshal.AllocHGlobal(256);Proc<GetInfo>("GetDllInfo")(pi);Console.WriteLine("GPU "+Marshal.ReadInt16(pi).ToString("X4")+" "+Marshal.PtrToStringAnsi(IntPtr.Add(pi,4)));if(Marshal.ReadInt16(pi)!=0x105)throw new Exception("Explicit API1.5 required");
  Proc<Fn>("PluginLoaded")();Console.WriteLine("Initiate "+Proc<Init>("InitiateGFX")(info));Proc<Fn>("RomOpen")();Console.WriteLine("RomOpen returned");
  for(int pass=0;pass<3;pass++){Proc<Fn>("ProcessDList")();Console.WriteLine("ProcessDList "+pass);Proc<Fn>("UpdateScreen")();Application.DoEvents();}
  IntPtr pixels;int width,height;Proc<Read>("ReadScreen")(out pixels,out width,out height);Console.WriteLine("ReadScreen "+width+"x"+height+" "+pixels);if(width<=0||height<=0||width>4096||height>4096||pixels==IntPtr.Zero)throw new Exception("Invalid readback");
  byte[] bytes=new byte[width*height*3];Marshal.Copy(pixels,bytes,0,bytes.Length);using(Bitmap im=new Bitmap(width,height,PixelFormat.Format24bppRgb)){BitmapData bd=im.LockBits(new Rectangle(0,0,width,height),ImageLockMode.WriteOnly,PixelFormat.Format24bppRgb);for(int y=0;y<height;y++)Marshal.Copy(bytes,y*width*3,IntPtr.Add(bd.Scan0,y*bd.Stride),width*3);im.UnlockBits(bd);im.RotateFlip(RotateFlipType.RotateNoneFlipY);im.Save(a[2],ImageFormat.Png);}
  Proc<Fn>("RomClosed")();Proc<Fn>("CloseDLL")();f.Dispose();return 0;
 }catch(Exception e){Console.Error.WriteLine(e);return 1;}}
}
