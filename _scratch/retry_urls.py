# -*- coding: utf-8 -*-
import requests, warnings
warnings.filterwarnings('ignore')
P={'http':'http://127.0.0.1:7890','https':'http://127.0.0.1:7890'}
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36','Accept':'text/html,application/xhtml+xml,*/*;q=0.8','Accept-Language':'zh-CN,zh;q=0.9,en;q=0.8'}
C=[
('OpenSCADA','https://github.com/OpenSCADA/OpenSCADA'),
('OpenSCADA2','https://github.com/oscada/OpenSCADA'),
('OpenWMS','https://github.com/openwms/org.openwms'),
('Camunda','https://camunda.com/'),
('Camunda2','https://github.com/camunda/camunda'),
('Suricata','https://github.com/OISF/suricata'),
('MESA','https://www.mesa.org/en/index.asp'),
('B2MML','https://www.mesa.org/en/B2MML.asp'),
('B2MML github','https://github.com/OpenMfg/B2MML'),
('SEMI','https://www.semi.org/en/standards-watch'),
('ISO','https://www.iso.org/standards.html'),
('CAx-IF','https://www.cax-if.org/cax/cax_stepLib.php'),
('WEF','https://initiatives.weforum.org/global-lighthouse-network/home'),
('NMPA','https://www.nmpa.gov.cn/xxgk/fgwj/index.html'),
('CAICT','https://www.caict.ac.cn/kxyj/'),
('NASA','https://www.nasa.gov/intelligent-systems-division/discovery-and-systems-health/pcoe/pcoe-data-set-repository'),
('PHM','https://phmsociety.org/'),
('PHM data','https://www.phmsociety.org/competition/phm/18'),
('CNAS','https://www.cnas.org.cn/'),
('CODESYS','https://www.codesys.com/'),
('UNSPSC2','https://www.ungm.org/Public/UNSPSC'),
('CFX','https://www.ipc.org/ipc-cfx'),
('ISO 22400','https://www.iso.org/standard/54497.html'),
('AIAG core tools','https://www.aiag.org/quality/automotive-core-tools'),
]
for n,u in C:
    try:
        r=requests.get(u,headers=H,proxies=P,timeout=25,allow_redirects=True,verify=False)
        print(r.status_code, n, u, '->', r.url)
    except Exception as e:
        print('ERR', n, u, type(e).__name__)