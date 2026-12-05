// ALIEN V3: independent D3D12 smoke test. No game assets or fake GPU results.
#include <windows.h>
#include <d3d12.h>
#include <dxgi1_4.h>
#include <d3dcompiler.h>
#include <wrl/client.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdarg>
using Microsoft::WRL::ComPtr;
static FILE *report;
static void line(const char *fmt, ...) {
    va_list a,b; va_start(a,fmt); va_copy(b,a);
    vfprintf(stdout,fmt,a); fputc('\n',stdout); fflush(stdout);
    if(report){vfprintf(report,fmt,b);fputc('\n',report);fflush(report);}
    va_end(b);va_end(a);
}
static void check(HRESULT h,const char *what) {
    line("%s hr=0x%08lx",what,(unsigned long)h);
    if(FAILED(h)) std::exit(1);
}
static D3D12_HEAP_PROPERTIES heap(D3D12_HEAP_TYPE t) {
    D3D12_HEAP_PROPERTIES p{};p.Type=t;p.CreationNodeMask=1;p.VisibleNodeMask=1;return p;
}
static D3D12_RESOURCE_DESC buf(UINT64 n,D3D12_RESOURCE_FLAGS flags=D3D12_RESOURCE_FLAG_NONE) {
    D3D12_RESOURCE_DESC d{};d.Dimension=D3D12_RESOURCE_DIMENSION_BUFFER;d.Width=n;d.Height=1;d.DepthOrArraySize=1;d.MipLevels=1;d.SampleDesc.Count=1;d.Layout=D3D12_TEXTURE_LAYOUT_ROW_MAJOR;d.Flags=flags;return d;
}
static void barrier(ID3D12GraphicsCommandList *l,ID3D12Resource *r,D3D12_RESOURCE_STATES a,D3D12_RESOURCE_STATES b) {
    D3D12_RESOURCE_BARRIER x{};x.Type=D3D12_RESOURCE_BARRIER_TYPE_TRANSITION;x.Transition.pResource=r;x.Transition.StateBefore=a;x.Transition.StateAfter=b;x.Transition.Subresource=D3D12_RESOURCE_BARRIER_ALL_SUBRESOURCES;l->ResourceBarrier(1,&x);
}
static ComPtr<ID3DBlob> shader(const char *s,const char *target) {
    ComPtr<ID3DBlob> code,err;line("compile %s begin",target);
    HRESULT h=D3DCompile(s,strlen(s),nullptr,nullptr,nullptr,"main",target,0,0,&code,&err);
    if(err)line("%s",(const char*)err->GetBufferPointer());check(h,"shader compile");return code;
}
static D3D12_SHADER_BYTECODE bytes(ID3DBlob *b){return {b->GetBufferPointer(),b->GetBufferSize()};}
static LRESULT CALLBACK window_proc(HWND h,UINT m,WPARAM w,LPARAM l){return DefWindowProcW(h,m,w,l);}
int main(int argc,char **argv) {
    bool warp=false,offscreen=false;
    for(int i=1;i<argc;i++){if(!strcmp(argv[i],"--warp"))warp=true;else if(!strcmp(argv[i],"--offscreen"))offscreen=true;else return 2;}
    wchar_t path[MAX_PATH];DWORD len=GetModuleFileNameW(nullptr,path,MAX_PATH);
    if(len&&len<MAX_PATH){wchar_t *slash=wcsrchr(path,L'\\');if(slash){slash[1]=0;if(wcslen(path)+20<MAX_PATH){wcscat(path,L"alien-v3-probe.log");report=_wfopen(path,L"w");}}}
    line("ALIEN V3 probe warp=%d offscreen=%d",warp,offscreen);
    ComPtr<IDXGIFactory4> factory;check(CreateDXGIFactory1(IID_PPV_ARGS(&factory)),"DXGI factory");
    ComPtr<IDXGIAdapter> adapter;if(warp)check(factory->EnumWarpAdapter(IID_PPV_ARGS(&adapter)),"WARP adapter");
    ComPtr<ID3D12Device> d;check(D3D12CreateDevice(adapter.Get(),D3D_FEATURE_LEVEL_11_0,IID_PPV_ARGS(&d)),"D3D12 device");
    D3D12_COMMAND_QUEUE_DESC qd{};ComPtr<ID3D12CommandQueue> q;check(d->CreateCommandQueue(&qd,IID_PPV_ARGS(&q)),"direct queue");
    ComPtr<ID3D12CommandAllocator> a;check(d->CreateCommandAllocator(D3D12_COMMAND_LIST_TYPE_DIRECT,IID_PPV_ARGS(&a)),"allocator");
    ComPtr<ID3D12GraphicsCommandList> l;check(d->CreateCommandList(0,D3D12_COMMAND_LIST_TYPE_DIRECT,a.Get(),nullptr,IID_PPV_ARGS(&l)),"command list");
    ComPtr<ID3D12Fence> f;check(d->CreateFence(0,D3D12_FENCE_FLAG_NONE,IID_PPV_ARGS(&f)),"fence");
    HANDLE event=CreateEventW(nullptr,FALSE,FALSE,nullptr);if(!event)return 3;
    UINT64 value=0;
    auto submit=[&](const char *stage){
        check(l->Close(),"close list");line("%s submit begin",stage);
        ID3D12CommandList *lists[]={l.Get()};q->ExecuteCommandLists(1,lists);line("%s submit returned",stage);
        check(q->Signal(f.Get(),++value),"queue signal");
        check(f->SetEventOnCompletion(value,event),"fence event");
        DWORD w=WaitForSingleObject(event,10000);line("%s wait=%lu completed=%llu",stage,(unsigned long)w,(unsigned long long)f->GetCompletedValue());
        if(w!=WAIT_OBJECT_0 || f->GetCompletedValue()==UINT64_MAX || f->GetCompletedValue()<value){line("FAIL: fence/device; removed=0x%08lx",(unsigned long)d->GetDeviceRemovedReason());std::exit(4);}
    };
    auto reset=[&](){check(a->Reset(),"reset allocator");check(l->Reset(a.Get(),nullptr),"reset list");};
    D3D12_ROOT_PARAMETER p{};p.ParameterType=D3D12_ROOT_PARAMETER_TYPE_UAV;p.ShaderVisibility=D3D12_SHADER_VISIBILITY_ALL;
    D3D12_ROOT_SIGNATURE_DESC rd{};rd.NumParameters=1;rd.pParameters=&p;
    auto root=[&](D3D12_ROOT_SIGNATURE_DESC &desc){
        ComPtr<ID3DBlob> b,e;check(D3D12SerializeRootSignature(&desc,D3D_ROOT_SIGNATURE_VERSION_1,&b,&e),"serialize root");
        ComPtr<ID3D12RootSignature> r;check(d->CreateRootSignature(0,b->GetBufferPointer(),b->GetBufferSize(),IID_PPV_ARGS(&r)),"root signature");return r;
    };
    auto cr=root(rd);auto cs=shader("RWByteAddressBuffer output:register(u0); [numthreads(1,1,1)] void main(){output.Store(0,0x12345678u);}","cs_5_0");
    D3D12_COMPUTE_PIPELINE_STATE_DESC cd{};cd.pRootSignature=cr.Get();cd.CS=bytes(cs.Get());
    ComPtr<ID3D12PipelineState> cp;line("compute PSO begin");check(d->CreateComputePipelineState(&cd,IID_PPV_ARGS(&cp)),"compute PSO end");
    auto dh=heap(D3D12_HEAP_TYPE_DEFAULT),rh=heap(D3D12_HEAP_TYPE_READBACK);auto bd=buf(256,D3D12_RESOURCE_FLAG_ALLOW_UNORDERED_ACCESS),br=buf(256);
    ComPtr<ID3D12Resource> gpu,read;
    check(d->CreateCommittedResource(&dh,D3D12_HEAP_FLAG_NONE,&bd,D3D12_RESOURCE_STATE_UNORDERED_ACCESS,nullptr,IID_PPV_ARGS(&gpu)),"compute buffer");
    check(d->CreateCommittedResource(&rh,D3D12_HEAP_FLAG_NONE,&br,D3D12_RESOURCE_STATE_COPY_DEST,nullptr,IID_PPV_ARGS(&read)),"compute readback");
    l->SetComputeRootSignature(cr.Get());l->SetPipelineState(cp.Get());l->SetComputeRootUnorderedAccessView(0,gpu->GetGPUVirtualAddress());l->Dispatch(1,1,1);
    barrier(l.Get(),gpu.Get(),D3D12_RESOURCE_STATE_UNORDERED_ACCESS,D3D12_RESOURCE_STATE_COPY_SOURCE);l->CopyBufferRegion(read.Get(),0,gpu.Get(),0,4);submit("compute");
    void *mapped=nullptr;D3D12_RANGE read4{0,4},none{0,0};check(read->Map(0,&read4,&mapped),"map compute");
    UINT actual=0;memcpy(&actual,mapped,4);read->Unmap(0,&none);line("compute value=0x%08x",actual);if(actual!=0x12345678u)return 5;
    reset();D3D12_ROOT_SIGNATURE_DESC gr{};gr.Flags=D3D12_ROOT_SIGNATURE_FLAG_ALLOW_INPUT_ASSEMBLER_INPUT_LAYOUT;auto graphicsRoot=root(gr);
    auto vs=shader("float4 main(uint i:SV_VertexID):SV_Position { float2 p[3]={float2(-1,-1),float2(-1,3),float2(3,-1)};return float4(p[i],0,1);}","vs_5_0");
    auto ps=shader("float4 main():SV_Target {return float4(1,0,0,1);}","ps_5_0");
    D3D12_GRAPHICS_PIPELINE_STATE_DESC gd{};gd.pRootSignature=graphicsRoot.Get();gd.VS=bytes(vs.Get());gd.PS=bytes(ps.Get());
    gd.BlendState.RenderTarget[0].SrcBlend=D3D12_BLEND_ONE;gd.BlendState.RenderTarget[0].DestBlend=D3D12_BLEND_ZERO;gd.BlendState.RenderTarget[0].BlendOp=D3D12_BLEND_OP_ADD;
    gd.BlendState.RenderTarget[0].SrcBlendAlpha=D3D12_BLEND_ONE;gd.BlendState.RenderTarget[0].DestBlendAlpha=D3D12_BLEND_ZERO;gd.BlendState.RenderTarget[0].BlendOpAlpha=D3D12_BLEND_OP_ADD;gd.BlendState.RenderTarget[0].LogicOp=D3D12_LOGIC_OP_NOOP;gd.BlendState.RenderTarget[0].RenderTargetWriteMask=D3D12_COLOR_WRITE_ENABLE_ALL;
    gd.SampleMask=UINT_MAX;gd.RasterizerState.FillMode=D3D12_FILL_MODE_SOLID;gd.RasterizerState.CullMode=D3D12_CULL_MODE_NONE;gd.RasterizerState.DepthClipEnable=TRUE;
    gd.DepthStencilState.DepthWriteMask=D3D12_DEPTH_WRITE_MASK_ZERO;gd.DepthStencilState.DepthFunc=D3D12_COMPARISON_FUNC_ALWAYS;
    gd.DepthStencilState.FrontFace={D3D12_STENCIL_OP_KEEP,D3D12_STENCIL_OP_KEEP,D3D12_STENCIL_OP_KEEP,D3D12_COMPARISON_FUNC_ALWAYS};gd.DepthStencilState.BackFace=gd.DepthStencilState.FrontFace;
    gd.PrimitiveTopologyType=D3D12_PRIMITIVE_TOPOLOGY_TYPE_TRIANGLE;gd.NumRenderTargets=1;gd.RTVFormats[0]=DXGI_FORMAT_R8G8B8A8_UNORM;gd.SampleDesc.Count=1;
    ComPtr<ID3D12PipelineState> gp;line("graphics PSO begin");check(d->CreateGraphicsPipelineState(&gd,IID_PPV_ARGS(&gp)),"graphics PSO end");
    D3D12_RESOURCE_DESC td{};td.Dimension=D3D12_RESOURCE_DIMENSION_TEXTURE2D;td.Width=16;td.Height=16;td.DepthOrArraySize=1;td.MipLevels=1;td.Format=DXGI_FORMAT_R8G8B8A8_UNORM;td.SampleDesc.Count=1;td.Flags=D3D12_RESOURCE_FLAG_ALLOW_RENDER_TARGET;
    ComPtr<ID3D12Resource> tex;check(d->CreateCommittedResource(&dh,D3D12_HEAP_FLAG_NONE,&td,D3D12_RESOURCE_STATE_RENDER_TARGET,nullptr,IID_PPV_ARGS(&tex)),"render target");
    D3D12_DESCRIPTOR_HEAP_DESC hd{};hd.Type=D3D12_DESCRIPTOR_HEAP_TYPE_RTV;hd.NumDescriptors=1;
    ComPtr<ID3D12DescriptorHeap> rtv;check(d->CreateDescriptorHeap(&hd,IID_PPV_ARGS(&rtv)),"RTV heap");auto slot=rtv->GetCPUDescriptorHandleForHeapStart();
    auto draw=[&](ID3D12Resource *target,UINT width,UINT height){
        d->CreateRenderTargetView(target,nullptr,slot);const FLOAT black[]={0,0,0,1};l->ClearRenderTargetView(slot,black,0,nullptr);
        D3D12_VIEWPORT vp{0,0,(float)width,(float)height,0,1};D3D12_RECT sc{0,0,(LONG)width,(LONG)height};
        l->RSSetViewports(1,&vp);l->RSSetScissorRects(1,&sc);l->OMSetRenderTargets(1,&slot,FALSE,nullptr);
        l->SetGraphicsRootSignature(graphicsRoot.Get());l->SetPipelineState(gp.Get());l->IASetPrimitiveTopology(D3D_PRIMITIVE_TOPOLOGY_TRIANGLELIST);l->DrawInstanced(3,1,0,0);
    };
    draw(tex.Get(),16,16);barrier(l.Get(),tex.Get(),D3D12_RESOURCE_STATE_RENDER_TARGET,D3D12_RESOURCE_STATE_COPY_SOURCE);
    D3D12_PLACED_SUBRESOURCE_FOOTPRINT fp{};UINT64 total=0;d->GetCopyableFootprints(&td,0,1,0,&fp,nullptr,nullptr,&total);
    auto rb=buf(total);ComPtr<ID3D12Resource> pixels;check(d->CreateCommittedResource(&rh,D3D12_HEAP_FLAG_NONE,&rb,D3D12_RESOURCE_STATE_COPY_DEST,nullptr,IID_PPV_ARGS(&pixels)),"pixel readback");
    D3D12_TEXTURE_COPY_LOCATION dst{},from{};dst.pResource=pixels.Get();dst.Type=D3D12_TEXTURE_COPY_TYPE_PLACED_FOOTPRINT;dst.PlacedFootprint=fp;from.pResource=tex.Get();from.Type=D3D12_TEXTURE_COPY_TYPE_SUBRESOURCE_INDEX;
    l->CopyTextureRegion(&dst,0,0,0,&from,nullptr);submit("graphics");
    SIZE_T offset=(SIZE_T)fp.Offset+8*fp.Footprint.RowPitch+8*4;D3D12_RANGE range{offset,offset+4};check(pixels->Map(0,&range,&mapped),"map pixels");
    unsigned char rgba[4];memcpy(rgba,(char*)mapped+offset,4);pixels->Unmap(0,&none);line("pixel RGBA=%u,%u,%u,%u",rgba[0],rgba[1],rgba[2],rgba[3]);if(rgba[0]!=255||rgba[1]!=0||rgba[2]!=0||rgba[3]!=255)return 6;
    if(!offscreen){
        WNDCLASSW wc{};wc.lpfnWndProc=window_proc;wc.hInstance=GetModuleHandleW(nullptr);wc.lpszClassName=L"AlienV3Probe";if(!RegisterClassW(&wc))return 7;
        HWND w=CreateWindowW(wc.lpszClassName,L"ALIEN V3 RED FRAME",WS_OVERLAPPEDWINDOW|WS_VISIBLE,0,0,320,240,nullptr,nullptr,wc.hInstance,nullptr);if(!w)return 7;
        DXGI_SWAP_CHAIN_DESC1 sd{};sd.Width=256;sd.Height=192;sd.Format=DXGI_FORMAT_R8G8B8A8_UNORM;sd.SampleDesc.Count=1;sd.BufferUsage=DXGI_USAGE_RENDER_TARGET_OUTPUT;sd.BufferCount=2;sd.SwapEffect=DXGI_SWAP_EFFECT_FLIP_DISCARD;
        ComPtr<IDXGISwapChain1> swap;line("swapchain begin");check(factory->CreateSwapChainForHwnd(q.Get(),w,&sd,nullptr,nullptr,&swap),"swapchain end");
        ComPtr<ID3D12Resource> back;check(swap->GetBuffer(0,IID_PPV_ARGS(&back)),"back buffer");
        reset();barrier(l.Get(),back.Get(),D3D12_RESOURCE_STATE_PRESENT,D3D12_RESOURCE_STATE_RENDER_TARGET);draw(back.Get(),256,192);barrier(l.Get(),back.Get(),D3D12_RESOURCE_STATE_RENDER_TARGET,D3D12_RESOURCE_STATE_PRESENT);submit("swapchain draw");
        line("present begin");HRESULT h=swap->Present(1,0);check(h,"present end");if(h!=S_OK){line("FAIL: present not S_OK");return 8;}
        // API success is not evidence of visible pixels; human verification is separate.
        line("Present accepted; verify red window visually.");
        ULONGLONG until=GetTickCount64()+2500;while(GetTickCount64()<until){MSG m;while(PeekMessageW(&m,nullptr,0,0,PM_REMOVE)){TranslateMessage(&m);DispatchMessageW(&m);}Sleep(10);}
        back.Reset();swap.Reset();DestroyWindow(w);
    }
    CloseHandle(event);line("PASS: compute and graphics readback%s",offscreen?" (presentation not tested)":"; Present returned S_OK");return 0;
}
