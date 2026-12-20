import React from 'react';
import {readFileSync} from 'node:fs';
import {afterEach, expect, it} from 'vitest';
import {cleanup, fireEvent, render, screen, within} from '@testing-library/react';
import WiringGuide from '../components/wiring-guide';
import type {BoardProfile} from '../lib/board-profiles';

const boards=JSON.parse(readFileSync('../../firmware/boards.json','utf8')) as BoardProfile[];
afterEach(cleanup);
for(const board of boards){
 it(`OLED wiring matches the ${board.id} firmware pins`,()=>{
  const {container}=render(<WiringGuide board={board}/>);
  const quickTable=screen.getByRole('table',{name:`Bảng kết nối chân linh kiện · ${board.name}`});
  expect(quickTable.compareDocumentPosition(screen.getByRole('img')) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  expect(within(quickTable).getByRole('row',{name:/Driver LED · GND \/ Source/})).toBeTruthy();
  expect(within(quickTable).getByRole('row',{name:/ESP32 · cấp nguồn/})).toBeTruthy();
  const sda=screen.getByRole('row',{name:/OLED SSD1306 · SDA/});
  const scl=screen.getByRole('row',{name:/OLED SSD1306 · SCL/});
  expect(within(sda).getByText(`GPIO${board.pins.oled_sda}`)).toBeTruthy();
  expect(within(scl).getByText(`GPIO${board.pins.oled_scl}`)).toBeTruthy();
  const diagram=screen.getByRole('img');
  expect(diagram.getAttribute('aria-label')).toContain(`OLED SDA GPIO${board.pins.oled_sda}, SCL GPIO${board.pins.oled_scl}`);
  fireEvent.click(screen.getByRole('button',{name:'OLED SSD1306'}));
  expect(screen.getByRole('button',{name:'OLED SSD1306'}).getAttribute('aria-pressed')).toBe('true');
  const groups=container.querySelectorAll('svg > g > g[opacity]');
  expect(groups).toHaveLength(5);
  expect(groups[3].getAttribute('opacity')).toBe('1');
  expect(groups[0].getAttribute('opacity')).toBe('0.16');
  const led=screen.getByRole('row',{name:/LED nút · IN driver riêng/});
  expect(within(led).getByText(`GPIO${board.pins.status_led}`)).toBeTruthy();
  fireEvent.click(screen.getByRole('button',{name:'LED nút 12–24V'}));
  expect(groups[4].getAttribute('opacity')).toBe('1');
  expect(groups[3].getAttribute('opacity')).toBe('0.16');
  expect(diagram.getAttribute('aria-label')).toContain(`LED driver GPIO${board.pins.status_led}`);
  expect(within(diagram).getByText('3V3 · cùng ESP32')).toBeTruthy();
  expect(within(diagram).getByText('100 kHz · 0x3C / 0x3D · logic 3.3V')).toBeTruthy();
 });
}
