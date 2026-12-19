import {afterEach,expect,it,vi} from 'vitest';
import {NextRequest} from 'next/server';
import {middleware} from '../middleware';
afterEach(()=>vi.unstubAllGlobals());
it('uses admin-only access for Studio, flash access for /flash',async()=>{
 const fetch=vi.fn(async()=>({ok:false,status:403}));vi.stubGlobal('fetch',fetch);
 const studio=await middleware(new NextRequest('https://sg.h2t.dev/firmware',{headers:{cookie:'h2t_session=test'}}));
 expect((fetch.mock.calls[0] as unknown as [string])[0]).toContain('/api/v1/firmware/studio/access');expect(studio.status).toBe(403);expect(await studio.text()).toContain('Quyền flash không cấp quyền Studio');
 await middleware(new NextRequest('https://sg.h2t.dev/flash',{headers:{cookie:'h2t_session=test'}}));
 expect((fetch.mock.calls[1] as unknown as [string])[0]).toContain('/api/v1/firmware/access');
});
it('redirects an anonymous request before showing the Studio',async()=>{
 const response=await middleware(new NextRequest('https://sg.h2t.dev/firmware'));
 expect(response.status).toBe(307);expect(response.headers.get('location')).toContain('next=%2Ffirmware');
});
