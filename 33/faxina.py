# -*- coding: utf-8 -*-
"""
🧹 FAXINA SK — celular (Termux). 05/12. A mesma tela do PC (dá para instalar como app).
Mostra onde está o espaço e marca sozinha só o LIXO CERTO:
  • instaladores velhos que o Claude mandou (fica o mais novo de cada);
  • cópias iguaizinhas (byte por byte) — fica 1.
Também lista: 🗄 backups pesados (com "marcar os velhos"), 📦 node_modules, 📏 maiores arquivos.
Nada é apagado sem você escrever APAGAR.

Usar:  1) só da 1ª vez: termux-setup-storage    2) python ~/faxina.py    3) abra http://127.0.0.1:8766
"""
import os, re, sys, json, time, base64, hashlib, shutil, threading
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

PORTA = int(os.environ.get('PORTA', '8766'))
WEB = {"app.js": "LyogRmF4aW5hIFNLIOKAlCBhIHRlbGEgKGEgbWVzbWEgbm8gY2VsdWxhciBlIG5vIFBDKS4gRmFsYSBjb20gbyBwcm9ncmFtYSBxdWUgcm9kYSBubyBhcGFyZWxobzoKICAgR0VUIC9pbmZvIMK3IFBPU1QgL2V4YW1pbmFyIMK3IEdFVCAvZXN0YWRvIMK3IEdFVCAvcmVzdWx0YWRvIMK3IFBPU1QgL2FwYWdhciAqLwp7CiAgY29uc3QgJCA9IChpKSA9PiBkb2N1bWVudC5nZXRFbGVtZW50QnlJZChpKTsKICBjb25zdCBlc2MgPSAocykgPT4gU3RyaW5nKHMpLnJlcGxhY2UoL1smPD4iJ10vZywgKGMpID0+ICh7ICcmJzogJyZhbXA7JywgJzwnOiAnJmx0OycsICc+JzogJyZndDsnLCAnIic6ICcmcXVvdDsnLCAiJyI6ICcmIzM5OycgfVtjXSkpOwogIGNvbnN0IGggPSAobikgPT4geyBmb3IgKGNvbnN0IHUgb2YgWydCJywgJ0tCJywgJ01CJywgJ0dCJywgJ1RCJ10pIHsgaWYgKG4gPCAxMDI0IHx8IHUgPT09ICdUQicpIHJldHVybiAodSA9PT0gJ0InIHx8IHUgPT09ICdLQicgPyBNYXRoLnJvdW5kKG4pIDogbi50b0ZpeGVkKDEpKS50b1N0cmluZygpLnJlcGxhY2UoJy4nLCAnLCcpICsgJyAnICsgdTsgbiAvPSAxMDI0OyB9IH07CiAgY29uc3QgZGF0YSA9ICh0KSA9PiB0ID8gbmV3IERhdGUodCAqIDEwMDApLnRvTG9jYWxlRGF0ZVN0cmluZygncHQtQlInKSA6ICcnOwogIGxldCBSID0gbnVsbCwgSU5GTyA9IG51bGwsIFVMVCA9ICcnOwogIGNvbnN0IG1hcmMgPSBuZXcgTWFwKCk7CiAgY29uc3QgY3VydG8gPSAocCkgPT4geyBpZiAoIVIpIHJldHVybiBwOyBmb3IgKGNvbnN0IHIgb2YgUi5yYWl6ZXMgfHwgW10pIGlmIChwLnN0YXJ0c1dpdGgocikpIHJldHVybiBwLnNsaWNlKHIubGVuZ3RoKS5yZXBsYWNlKC9eW1xcL10vLCAnJykgfHwgcDsgcmV0dXJuIHA7IH07CiAgYXN5bmMgZnVuY3Rpb24gcG9zdCh1LCBkKSB7IGNvbnN0IHIgPSBhd2FpdCBmZXRjaCh1LCB7IG1ldGhvZDogJ1BPU1QnLCBoZWFkZXJzOiB7ICdDb250ZW50LVR5cGUnOiAnYXBwbGljYXRpb24vanNvbicgfSwgYm9keTogSlNPTi5zdHJpbmdpZnkoZCB8fCB7fSkgfSk7IHJldHVybiByLmpzb24oKTsgfQoKICBjb25zdCBBQkFTID0gW1snc3VnJywgJ/Cfp7kgTGl4byBjZXJ0byddLCBbJ2JrcCcsICfwn5eEIEJhY2t1cHMnXSwgWydubScsICfwn5OmIG5vZGVfbW9kdWxlcyddLCBbJ21haScsICfwn5OPIE1haW9yZXMnXSwgWydwYXMnLCAn8J+TgSBQYXN0YXMnXV07CiAgJCgnYWJhcycpLmlubmVySFRNTCA9IEFCQVMubWFwKChbaywgdF0sIGkpID0+ICc8YnV0dG9uIGNsYXNzPSJidCIgZGF0YS1pcj0iJyArIGsgKyAnIiBhcmlhLXByZXNzZWQ9IicgKyAoaSA9PT0gMCkgKyAnIj4nICsgdCArICc8L2J1dHRvbj4nKS5qb2luKCcnKTsKICAkKCdhYmFzJykub25jbGljayA9IChlKSA9PiB7IGNvbnN0IGIgPSBlLnRhcmdldC5jbG9zZXN0KCdbZGF0YS1pcl0nKTsgaWYgKCFiKSByZXR1cm47IGRvY3VtZW50LnF1ZXJ5U2VsZWN0b3JBbGwoJ1tkYXRhLWlyXScpLmZvckVhY2goKHgpID0+IHguc2V0QXR0cmlidXRlKCdhcmlhLXByZXNzZWQnLCB4ID09PSBiKSk7IGRvY3VtZW50LnF1ZXJ5U2VsZWN0b3JBbGwoJ3NlY3Rpb25bZGF0YS1hYmFdJykuZm9yRWFjaCgocykgPT4gcy5oaWRkZW4gPSBzLmRhdGFzZXQuYWJhICE9PSBiLmRhdGFzZXQuaXIpOyB9OwoKICAvLyDwn5OCIHBhc3RhcyAobm8gUEMgZMOhIHBhcmEgZXNjb2xoZXI7IG5vIGNlbHVsYXIgw6kgbyBhcm1hemVuYW1lbnRvIGludGVpcm8pCiAgbGV0IGVzY29saGlkYXMgPSBbXTsKICBmdW5jdGlvbiBwaW50YXJSYWl6ZXMoKSB7CiAgICBjb25zdCB0b2RhcyA9IFsuLi5uZXcgU2V0KFsuLi4oSU5GTy5yYWl6ZXMgfHwgW10pLCAuLi5lc2NvbGhpZGFzXSldOwogICAgJCgncmFpemVzJykuaW5uZXJIVE1MID0gdG9kYXMubWFwKChyKSA9PiAnPGxhYmVsIGNsYXNzPSJyYWl6Ij48aW5wdXQgdHlwZT0iY2hlY2tib3giIGRhdGEtcmFpej0iJyArIGVzYyhyKSArICciJyArIChlc2NvbGhpZGFzLmluY2x1ZGVzKHIpID8gJyBjaGVja2VkJyA6ICcnKSArICc+PHNwYW4+JyArIGVzYyhyKSArICc8L3NwYW4+PC9sYWJlbD4nKS5qb2luKCcnKTsKICB9CiAgJCgncmFpemVzJykub25jaGFuZ2UgPSAoZSkgPT4geyBjb25zdCByID0gZS50YXJnZXQuZGF0YXNldC5yYWl6OyBpZiAoIXIpIHJldHVybjsgZXNjb2xoaWRhcyA9IGUudGFyZ2V0LmNoZWNrZWQgPyBbLi4ubmV3IFNldChbLi4uZXNjb2xoaWRhcywgcl0pXSA6IGVzY29saGlkYXMuZmlsdGVyKCh4KSA9PiB4ICE9PSByKTsgfTsKICAkKCdhZGQtcmFpeicpLm9uY2xpY2sgPSAoKSA9PiB7IGNvbnN0IHYgPSAkKCdub3ZhLXJhaXonKS52YWx1ZS50cmltKCk7IGlmICghdikgcmV0dXJuOyBJTkZPLnJhaXplcy5wdXNoKHYpOyBlc2NvbGhpZGFzLnB1c2godik7ICQoJ25vdmEtcmFpeicpLnZhbHVlID0gJyc7IHBpbnRhclJhaXplcygpOyB9OwogICQoJ2xlcicpLm9uY2xpY2sgPSBhc3luYyAoKSA9PiB7IGlmICghZXNjb2xoaWRhcy5sZW5ndGgpIHJldHVybiBhdmlzbygnTWFycXVlIHBlbG8gbWVub3MgdW1hIHBhc3RhLicpOyBhd2FpdCBwb3N0KCcvZXhhbWluYXInLCB7IHJhaXplczogZXNjb2xoaWRhcyB9KTsgJCgnY29ycG8nKS5oaWRkZW4gPSB0cnVlOyAkKCdyb2QnKS5oaWRkZW4gPSB0cnVlOyBVTFQgPSAnJzsgZXNwZXJhcigpOyB9OwoKICBhc3luYyBmdW5jdGlvbiBlc3BlcmFyKCkgewogICAgZm9yICg7OykgewogICAgICBsZXQgZTsgdHJ5IHsgZSA9IGF3YWl0IChhd2FpdCBmZXRjaCgnL2VzdGFkbycpKS5qc29uKCk7IH0gY2F0Y2ggKHgpIHsgJCgndG9wbycpLmlubmVySFRNTCA9ICc8YiBzdHlsZT0iY29sb3I6dmFyKC0tcnVpbSkiPuKaoCBPIHByb2dyYW1hIGRhIGZheGluYSBuw6NvIGVzdMOhIGxpZ2Fkby4gTm8gY2VsdWxhcjogYWJyYSBvIFRlcm11eCBlIGVzY3JldmEgPGNvZGU+cHl0aG9uIH4vZmF4aW5hLnB5PC9jb2RlPi4gTm8gUEM6IGFicmEgbyBGYXhpbmFTSy5leGUuPC9iPic7IHJldHVybjsgfQogICAgICBpZiAoZS5mYXNlID09PSAnZXJybycpIHsgJCgndG9wbycpLmlubmVySFRNTCA9ICc8YiBzdHlsZT0iY29sb3I6dmFyKC0tcnVpbSkiPuKaoCAnICsgZXNjKGUubXNnKSArICc8L2I+JzsgcmV0dXJuOyB9CiAgICAgIGlmIChlLmZhc2UgPT09ICdwcm9udG8nICYmIGUudGVtKSBicmVhazsKICAgICAgJCgndG9wbycpLmlubmVySFRNTCA9ICc8c3BhbiBjbGFzcz0ibXV0Ij7ij7MgJyArIGVzYyhlLm1zZyB8fCAnbGVuZG/igKYnKSArICcgJyArIChlLmxpZG9zIHx8IDApLnRvTG9jYWxlU3RyaW5nKCdwdC1CUicpICsgJyBhcnF1aXZvcyBsaWRvczwvc3Bhbj4nOwogICAgICBhd2FpdCBuZXcgUHJvbWlzZSgocikgPT4gc2V0VGltZW91dChyLCA5MDApKTsKICAgIH0KICAgIFIgPSBhd2FpdCAoYXdhaXQgZmV0Y2goJy9yZXN1bHRhZG8nKSkuanNvbigpOyBwaW50YXIoKTsKICB9CiAgZnVuY3Rpb24gbGluaGEoYSwgY2ssIHN1YikgewogICAgcmV0dXJuICc8bGFiZWwgY2xhc3M9ImxpbiI+PGlucHV0IHR5cGU9ImNoZWNrYm94IiBkYXRhLXA9IicgKyBlc2MoYS5wKSArICciIGRhdGEtbj0iJyArIGEubiArICciJyArIChjayA/ICcgY2hlY2tlZCcgOiAnJykgKyAnPjxzcGFuPicgKyAoYS5wYXN0YSA/ICfwn5OBICcgOiAnJykgKyBlc2MoY3VydG8oYS5wKSkgKyAoc3ViID8gJzxzbWFsbCBjbGFzcz0ic3ViIj4nICsgZXNjKHN1YikgKyAnPC9zbWFsbD4nIDogJycpICsgJzwvc3Bhbj48c21hbGw+JyArIGgoYS5uKSArICc8L3NtYWxsPjwvbGFiZWw+JzsKICB9CiAgY29uc3QgbGlzdGEgPSAobCwgY2ssIHN1YiwgdmF6aW8pID0+IGwubGVuZ3RoID8gbC5tYXAoKGEpID0+IGxpbmhhKGEsIGNrKGEpLCBzdWIoYSkpKS5qb2luKCcnKSA6ICc8cCBjbGFzcz0ibXV0Ij4nICsgdmF6aW8gKyAnPC9wPic7CiAgZnVuY3Rpb24gcGludGFyKCkgewogICAgbWFyYy5jbGVhcigpOyBSLnN1Z2VyaWRvcy5mb3JFYWNoKChhKSA9PiBtYXJjLnNldChhLnAsIGEubikpOwogICAgJCgndG9wbycpLmlubmVySFRNTCA9IFVMVCArIChSLnRvdGFsID8gJzxkaXYgY2xhc3M9ImdyYW5kZSI+JyArIGgoUi5saXZyZSkgKyAnIGxpdnJlczwvZGl2PjxkaXYgY2xhc3M9Im11dCI+ZGUgJyArIGgoUi50b3RhbCkgKyAnIMK3ICcgOiAnPGRpdiBjbGFzcz0ibXV0Ij4nKSArICdsaSAnICsgUi5uLnRvTG9jYWxlU3RyaW5nKCdwdC1CUicpICsgJyBhcnF1aXZvcyBlbSAnICsgUi5zZWcgKyAnIHM8L2Rpdj4nOwogICAgY29uc3QgbXggPSBNYXRoLm1heCgxLCAuLi5SLnRpcG9zLm1hcCgodCkgPT4gdFsxXSkpOwogICAgJCgndGlwb3MnKS5pbm5lckhUTUwgPSBSLnRpcG9zLm1hcCgoW24sIHZdKSA9PiAnPGRpdiBjbGFzcz0ibGluIiBzdHlsZT0iZGlzcGxheTpibG9jayI+PGRpdiBzdHlsZT0iZGlzcGxheTpmbGV4O2p1c3RpZnktY29udGVudDpzcGFjZS1iZXR3ZWVuO2dhcDo4cHgiPjxzcGFuPicgKyBlc2MobikgKyAnPC9zcGFuPjxzbWFsbD4nICsgaCh2KSArICc8L3NtYWxsPjwvZGl2PjxkaXYgY2xhc3M9ImJhcnJhIiBzdHlsZT0id2lkdGg6JyArIE1hdGgubWF4KDEsIHYgLyBteCAqIDEwMCkgKyAnJSI+PC9kaXY+PC9kaXY+Jykuam9pbignJyk7CiAgICBjb25zdCB0b3QgPSAobCkgPT4gaChsLnJlZHVjZSgocywgYSkgPT4gcyArIGEubiwgMCkpOwogICAgJCgnbC1zdWcnKS5pbm5lckhUTUwgPSAoUi5zdWdlcmlkb3MubGVuZ3RoID8gJzxwIGNsYXNzPSJtdXQiIHN0eWxlPSJtYXJnaW46NHB4IDAiPicgKyBSLnN1Z2VyaWRvcy5sZW5ndGggKyAnIGFycXVpdm8ocykgwrcgJyArIHRvdChSLnN1Z2VyaWRvcykgKyAnPC9wPicgOiAnJykgKyBsaXN0YShSLnN1Z2VyaWRvcywgKCkgPT4gdHJ1ZSwgKGEpID0+IGEucG9yLCAnTmVuaHVtIGxpeG8gY2VydG8gZW5jb250cmFkby4gVmVqYSBhcyBvdXRyYXMgYWJhcy4nKTsKICAgICQoJ2wtYmtwJykuaW5uZXJIVE1MID0gKFIuYmFja3Vwcy5sZW5ndGggPyAnPHAgY2xhc3M9Im11dCIgc3R5bGU9Im1hcmdpbjo0cHggMCI+JyArIFIuYmFja3Vwcy5sZW5ndGggKyAnIGJhY2t1cChzKSDCtyAnICsgdG90KFIuYmFja3VwcykgKyAnPC9wPicgOiAnJykgKyBsaXN0YShSLmJhY2t1cHMsIChhKSA9PiBtYXJjLmhhcyhhLnApLCAoYSkgPT4gZGF0YShhLm0pICsgKGEudmVsaG8gPyAnIMK3IHRlbSB1bSBtYWlzIG5vdm8gaWd1YWwnIDogJyDCtyBvIG1haXMgbm92bycpLCAnTmVuaHVtIGJhY2t1cCBwZXNhZG8gZW5jb250cmFkby4nKTsKICAgICQoJ2wtbm0nKS5pbm5lckhUTUwgPSAoUi5ubS5sZW5ndGggPyAnPHAgY2xhc3M9Im11dCIgc3R5bGU9Im1hcmdpbjo0cHggMCI+JyArIFIubm0ubGVuZ3RoICsgJyBwYXN0YShzKSDCtyAnICsgdG90KFIubm0pICsgJzwvcD4nIDogJycpICsgbGlzdGEoUi5ubSwgKCkgPT4gZmFsc2UsIChhKSA9PiBhLnBvciwgJ05lbmh1bWEgbm9kZV9tb2R1bGVzIGVuY29udHJhZGEuJyk7CiAgICAkKCdsLW1haScpLmlubmVySFRNTCA9IGxpc3RhKFIubWFpb3JlcywgKGEpID0+IG1hcmMuaGFzKGEucCksIChhKSA9PiBkYXRhKGEubSksICcnKTsKICAgICQoJ2wtcGFzJykuaW5uZXJIVE1MID0gUi5wYXN0YXMubWFwKChbbiwgdl0pID0+ICc8ZGl2IGNsYXNzPSJsaW4iPjxzcGFuPvCfk4EgJyArIGVzYyhjdXJ0byhuKSkgKyAnPC9zcGFuPjxzbWFsbD4nICsgaCh2KSArICc8L3NtYWxsPjwvZGl2PicpLmpvaW4oJycpOwogICAgJCgnY29ycG8nKS5oaWRkZW4gPSBmYWxzZTsgJCgncm9kJykuaGlkZGVuID0gZmFsc2U7IHRvdGFsKCk7CiAgfQogIGZ1bmN0aW9uIHRvdGFsKCkgeyBsZXQgbiA9IDA7IG1hcmMuZm9yRWFjaCgodikgPT4gbiArPSB2KTsgJCgnc2VsJykudGV4dENvbnRlbnQgPSAnTWFyY2Fkb3M6ICcgKyBtYXJjLnNpemUgKyAnICgnICsgaChuKSArICcpJzsgZG9jdW1lbnQucXVlcnlTZWxlY3RvckFsbCgnW2RhdGEtcF0nKS5mb3JFYWNoKChjKSA9PiBjLmNoZWNrZWQgPSBtYXJjLmhhcyhjLmRhdGFzZXQucCkpOyB9CiAgZnVuY3Rpb24gYXZpc28odCkgeyAkKCdzZWwnKS50ZXh0Q29udGVudCA9ICfimqAgJyArIHQ7IH0KICBkb2N1bWVudC5hZGRFdmVudExpc3RlbmVyKCdjaGFuZ2UnLCAoZSkgPT4geyBjb25zdCBjID0gZS50YXJnZXQuY2xvc2VzdCgnW2RhdGEtcF0nKTsgaWYgKCFjKSByZXR1cm47IGMuY2hlY2tlZCA/IG1hcmMuc2V0KGMuZGF0YXNldC5wLCArYy5kYXRhc2V0Lm4pIDogbWFyYy5kZWxldGUoYy5kYXRhc2V0LnApOyB0b3RhbCgpOyB9KTsKICAkKCdia3AtdmVsaG9zJykub25jbGljayA9ICgpID0+IHsgUi5iYWNrdXBzLmZvckVhY2goKGEpID0+IHsgaWYgKGEudmVsaG8pIG1hcmMuc2V0KGEucCwgYS5uKTsgfSk7IHRvdGFsKCk7IH07CiAgJCgnbm0tdG9kb3MnKS5vbmNsaWNrID0gKCkgPT4geyBSLm5tLmZvckVhY2goKGEpID0+IG1hcmMuc2V0KGEucCwgYS5uKSk7IHRvdGFsKCk7IH07CiAgJCgnYXBhZycpLm9uY2xpY2sgPSBhc3luYyAoKSA9PiB7CiAgICBpZiAoIW1hcmMuc2l6ZSkgcmV0dXJuIGF2aXNvKCdOYWRhIG1hcmNhZG8uJyk7CiAgICBpZiAoJCgncGFsJykudmFsdWUudHJpbSgpLnRvVXBwZXJDYXNlKCkgIT09ICdBUEFHQVInKSByZXR1cm4gYXZpc28oJ0VzY3JldmEgQVBBR0FSIG5hIGNhaXhpbmhhIHBhcmEgY29uZmlybWFyLicpOwogICAgJCgnYXBhZycpLmRpc2FibGVkID0gdHJ1ZTsgJCgnc2VsJykudGV4dENvbnRlbnQgPSAnQXBhZ2FuZG/igKYnOwogICAgY29uc3QgciA9IGF3YWl0IHBvc3QoJy9hcGFnYXInLCB7IHBhbGF2cmE6ICdBUEFHQVInLCBsaXN0YTogWy4uLm1hcmMua2V5cygpXSB9KTsKICAgICQoJ2FwYWcnKS5kaXNhYmxlZCA9IGZhbHNlOyAkKCdwYWwnKS52YWx1ZSA9ICcnOwogICAgaWYgKHIuZXJybykgcmV0dXJuIGF2aXNvKHIuZXJybyk7CiAgICBVTFQgPSAnPGIgc3R5bGU9ImNvbG9yOnZhcigtLW9rKSI+4pyFIEFwYWd1ZWkgJyArIHIuYXBhZ2Fkb3MgKyAnIGl0ZW0obnMpIGUgbGliZXJlaSAnICsgaChyLmxpYmVyb3UpICsgJy48L2I+JyArIChyLmZhbGhvdSAmJiByLmZhbGhvdS5sZW5ndGggPyAnIDxzcGFuIGNsYXNzPSJtdXQiPihuw6NvIGNvbnNlZ3VpICcgKyByLmZhbGhvdS5sZW5ndGggKyAnKTwvc3Bhbj4nIDogJycpICsgJzxicj4nOwogICAgJCgndG9wbycpLmlubmVySFRNTCA9IFVMVCArICc8c3BhbiBjbGFzcz0ibXV0Ij5MZW5kbyBkZSBub3Zv4oCmPC9zcGFuPic7ICQoJ2NvcnBvJykuaGlkZGVuID0gdHJ1ZTsgJCgncm9kJykuaGlkZGVuID0gdHJ1ZTsgc2V0VGltZW91dChlc3BlcmFyLCAxMjAwKTsKICB9OwogIChhc3luYyAoKSA9PiB7CiAgICB0cnkgeyBJTkZPID0gYXdhaXQgKGF3YWl0IGZldGNoKCcvaW5mbycpKS5qc29uKCk7IH0gY2F0Y2ggKGUpIHsgSU5GTyA9IHsgc2lzdGVtYTogJz8nLCByYWl6ZXM6IFtdLCBlc2NvbGhpZGFzOiBbXSB9OyB9CiAgICAkKCdvbmRlJykudGV4dENvbnRlbnQgPSBJTkZPLnNpc3RlbWEgPT09ICdwYycgPyAn8J+SuyBDb21wdXRhZG9yJyA6IElORk8uc2lzdGVtYSA9PT0gJ2NlbHVsYXInID8gJ/Cfk7EgQ2VsdWxhcicgOiAnJzsKICAgIGVzY29saGlkYXMgPSBJTkZPLmVzY29saGlkYXMgfHwgW107CiAgICBpZiAoSU5GTy5zaXN0ZW1hID09PSAncGMnKSB7ICQoJ3Bhc3Rhcy1ib3gnKS5oaWRkZW4gPSBmYWxzZTsgcGludGFyUmFpemVzKCk7IH0KICAgIGVzcGVyYXIoKTsKICB9KSgpOwogIGlmICgnc2VydmljZVdvcmtlcicgaW4gbmF2aWdhdG9yKSBuYXZpZ2F0b3Iuc2VydmljZVdvcmtlci5yZWdpc3Rlcignc3cuanMnKS5jYXRjaCgoKSA9PiB7fSk7Cn0K", "estilo.css": "OnJvb3R7Y29sb3Itc2NoZW1lOmxpZ2h0IGRhcms7LS1iZzpsaWdodC1kYXJrKCNmZmYsIzE1MTcxYSk7LS1pbms6bGlnaHQtZGFyaygjMTYxODFiLCNlY2VlZjEpOy0tbXV0OmxpZ2h0LWRhcmsoIzViNjE2OCwjYTNhOWIxKTstLWxpbmU6bGlnaHQtZGFyaygjZDZkYWUwLCMzMDM0M2EpOy0tcGFuOmxpZ2h0LWRhcmsoI2Y0ZjZmOCwjMWQyMDI0KTstLWFjYzpsaWdodC1kYXJrKCMxZDRlZDgsIzdhYTJmZik7LS1ydWltOmxpZ2h0LWRhcmsoI2I0MjMxOCwjZmY4YTgwKTstLW9rOmxpZ2h0LWRhcmsoIzBhN2EzZCwjNWZkMDhmKX0KKntib3gtc2l6aW5nOmJvcmRlci1ib3g7bWluLXdpZHRoOjB9Cmh0bWwsYm9keXtvdmVyc2Nyb2xsLWJlaGF2aW9yOm5vbmV9CmJvZHl7bWFyZ2luOjA7YmFja2dyb3VuZDp2YXIoLS1iZyk7Y29sb3I6dmFyKC0taW5rKTtmb250OjE2cHgvMS41IHN5c3RlbS11aSwiU2Vnb2UgVUkiLHNhbnMtc2VyaWZ9Ci53e21heC13aWR0aDo5MDBweDttYXJnaW46MCBhdXRvO3BhZGRpbmc6MTRweCAxNnB4IDE0MHB4O3BhZGRpbmctdG9wOm1heCgxNHB4LGVudihzYWZlLWFyZWEtaW5zZXQtdG9wKSl9CmhlYWRlcntkaXNwbGF5OmZsZXg7YWxpZ24taXRlbXM6Y2VudGVyO2dhcDoxMHB4O2ZsZXgtd3JhcDp3cmFwfQpoMXtmb250LXNpemU6MjZweDttYXJnaW46MH1oMntmb250LXNpemU6MThweDttYXJnaW46MThweCAwIDZweH0KLmNoaXB7Zm9udC1zaXplOjEzcHg7Ym9yZGVyOjFweCBzb2xpZCB2YXIoLS1saW5lKTtib3JkZXItcmFkaXVzOjk5cHg7cGFkZGluZzoycHggMTBweDtjb2xvcjp2YXIoLS1tdXQpfQoubXV0e2NvbG9yOnZhcigtLW11dCk7Zm9udC1zaXplOjE0cHh9Ci5jeHtib3JkZXI6MXB4IHNvbGlkIHZhcigtLWxpbmUpO2JhY2tncm91bmQ6dmFyKC0tcGFuKTtib3JkZXItcmFkaXVzOjEwcHg7cGFkZGluZzo4cHggMTBweDttYXJnaW46OHB4IDB9Ci5saW57ZGlzcGxheTpmbGV4O2dhcDo4cHg7YWxpZ24taXRlbXM6ZmxleC1zdGFydDtwYWRkaW5nOjdweCAwO2JvcmRlci1ib3R0b206MXB4IHNvbGlkIHZhcigtLWxpbmUpfQoubGluOmxhc3QtY2hpbGR7Ym9yZGVyLWJvdHRvbTowfQoubGluIHNwYW57ZmxleDoxO292ZXJmbG93LXdyYXA6YW55d2hlcmU7Zm9udC1zaXplOjE0cHh9Ci5saW4gc21hbGx7d2hpdGUtc3BhY2U6bm93cmFwO2ZvbnQtc2l6ZToxM3B4O2NvbG9yOnZhcigtLW11dCl9Ci5saW4gaW5wdXRbdHlwZT1jaGVja2JveF17d2lkdGg6MjJweDtoZWlnaHQ6MjJweDtmbGV4OjAgMCBhdXRvfQouc3Vie2Rpc3BsYXk6YmxvY2s7d2hpdGUtc3BhY2U6bm9ybWFsO2NvbG9yOnZhcigtLW11dCk7Zm9udC1zaXplOjEycHh9Ci5iYXJyYXtoZWlnaHQ6MTBweDtib3JkZXItcmFkaXVzOjVweDtiYWNrZ3JvdW5kOnZhcigtLWFjYyl9Ci5saW5oYXtkaXNwbGF5OmZsZXg7Z2FwOjZweDttYXJnaW46NnB4IDB9Ci5saW5oYSBpbnB1dHtmbGV4OjF9CmlucHV0W3R5cGU9dGV4dF17Zm9udDoxNnB4IHN5c3RlbS11aTtwYWRkaW5nOjEwcHg7Ym9yZGVyOjFweCBzb2xpZCB2YXIoLS1saW5lKTtib3JkZXItcmFkaXVzOjEwcHg7YmFja2dyb3VuZDp2YXIoLS1iZyk7Y29sb3I6dmFyKC0taW5rKX0KLmJ0e21pbi1oZWlnaHQ6NDRweDtwYWRkaW5nOjZweCAxNHB4O2JvcmRlcjoxcHggc29saWQgdmFyKC0tbGluZSk7YmFja2dyb3VuZDp2YXIoLS1iZyk7Y29sb3I6dmFyKC0taW5rKTtib3JkZXItcmFkaXVzOjEwcHg7Zm9udDppbmhlcml0O2N1cnNvcjpwb2ludGVyfQouYnQucHF7bWluLWhlaWdodDozNnB4O2ZvbnQtc2l6ZToxNHB4O3BhZGRpbmc6NHB4IDEwcHh9Ci5idC5me2JhY2tncm91bmQ6dmFyKC0tcnVpbSk7Ym9yZGVyLWNvbG9yOnZhcigtLXJ1aW0pO2NvbG9yOiNmZmY7Zm9udC13ZWlnaHQ6NzAwfQouYnQuZjJ7YmFja2dyb3VuZDp2YXIoLS1hY2MpO2JvcmRlci1jb2xvcjp2YXIoLS1hY2MpO2NvbG9yOiNmZmY7Zm9udC13ZWlnaHQ6NzAwO3dpZHRoOjEwMCV9Ci5hYmFze2Rpc3BsYXk6ZmxleDtnYXA6NnB4O2ZsZXgtd3JhcDp3cmFwO21hcmdpbi10b3A6MTBweH0KLmFiYXMgLmJ0W2FyaWEtcHJlc3NlZD10cnVlXXtiYWNrZ3JvdW5kOnZhcigtLWFjYyk7Y29sb3I6I2ZmZjtib3JkZXItY29sb3I6dmFyKC0tYWNjKX0KZm9vdGVye3Bvc2l0aW9uOmZpeGVkO2xlZnQ6MDtyaWdodDowO2JvdHRvbTowO2JhY2tncm91bmQ6dmFyKC0tYmcpO2JvcmRlci10b3A6MXB4IHNvbGlkIHZhcigtLWxpbmUpO3BhZGRpbmc6MTBweCAxNnB4IGNhbGMoMTBweCArIGVudihzYWZlLWFyZWEtaW5zZXQtYm90dG9tKSl9CmZvb3RlciBkaXZ7bWF4LXdpZHRoOjkwMHB4O21hcmdpbjowIGF1dG87ZGlzcGxheTpmbGV4O2dhcDo4cHg7YWxpZ24taXRlbXM6Y2VudGVyO2ZsZXgtd3JhcDp3cmFwfQojc2Vse2ZsZXg6MSAxIDEyZW07Zm9udC1zaXplOjE0cHh9CiNwYWx7d2lkdGg6OC41ZW19Ci5ncmFuZGV7Zm9udC1zaXplOjMwcHg7Zm9udC13ZWlnaHQ6ODAwfQoucmFpentkaXNwbGF5OmZsZXg7Z2FwOjhweDthbGlnbi1pdGVtczpjZW50ZXI7cGFkZGluZzo0cHggMH0KLnJhaXogc3BhbntmbGV4OjE7b3ZlcmZsb3ctd3JhcDphbnl3aGVyZTtmb250LXNpemU6MTRweH0K", "icone.svg": "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCA1MTIgNTEyIj48cmVjdCB3aWR0aD0iNTEyIiBoZWlnaHQ9IjUxMiIgcng9Ijk2IiBmaWxsPSIjMWQ0ZWQ4Ii8+PHBhdGggZD0iTTMwMCA3MGw0MCAyMC05MCAxODAtNDAtMjB6IiBmaWxsPSIjZjJjMTRlIi8+PHBhdGggZD0iTTE1MCAyNjBoMjAwbDMwIDE3MEgxMjB6IiBmaWxsPSIjZmZmIi8+PHBhdGggZD0iTTE3MCAzMDB2MTAwTTIxNSAzMDB2MTAwTTI2MCAzMDB2MTAwTTMwNSAzMDB2MTAwIiBzdHJva2U9IiMxZDRlZDgiIHN0cm9rZS13aWR0aD0iMTgiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIvPjwvc3ZnPgo=", "index.html": "PCFkb2N0eXBlIGh0bWw+PGh0bWwgbGFuZz0icHQtQlIiPjxoZWFkPjxtZXRhIGNoYXJzZXQ9InV0Zi04Ij4KPG1ldGEgbmFtZT0idmlld3BvcnQiIGNvbnRlbnQ9IndpZHRoPWRldmljZS13aWR0aCxpbml0aWFsLXNjYWxlPTEsdmlld3BvcnQtZml0PWNvdmVyIj4KPG1ldGEgbmFtZT0idGhlbWUtY29sb3IiIGNvbnRlbnQ9IiMxZDRlZDgiPgo8bGluayByZWw9Im1hbmlmZXN0IiBocmVmPSJtYW5pZmVzdC53ZWJtYW5pZmVzdCI+PGxpbmsgcmVsPSJpY29uIiBocmVmPSJpY29uZS5zdmciPgo8dGl0bGU+RmF4aW5hIFNLPC90aXRsZT4KPGxpbmsgcmVsPSJzdHlsZXNoZWV0IiBocmVmPSJlc3RpbG8uY3NzIj4KPC9oZWFkPjxib2R5PjxkaXYgY2xhc3M9InciPgo8aGVhZGVyPjxoMT7wn6e5IEZheGluYSBTSzwvaDE+PHNwYW4gY2xhc3M9ImNoaXAiIGlkPSJvbmRlIj48L3NwYW4+PC9oZWFkZXI+CjxwIGNsYXNzPSJtdXQiPlZvY8OqIGVzY29saGUgbyBxdWUgc2FpLiBTw7MgdmVtIG1hcmNhZG8gc296aW5obyBvIDxiPmxpeG8gY2VydG88L2I+OiBpbnN0YWxhZG9yZXMgdmVsaG9zIChmaWNhIG8gbWFpcyBub3ZvIGRlIGNhZGEpIGUgY8OzcGlhcyBpZ3VhaXppbmhhcyAoZmljYSAxKS4gTmFkYSDDqSBhcGFnYWRvIHNlbSB2b2PDqiBlc2NyZXZlciA8Yj5BUEFHQVI8L2I+LjwvcD4KCjxzZWN0aW9uIGNsYXNzPSJjeCIgaWQ9InBhc3Rhcy1ib3giIGhpZGRlbj4KICA8Yj7wn5OCIE9uZGUgcHJvY3VyYXI8L2I+CiAgPGRpdiBpZD0icmFpemVzIj48L2Rpdj4KICA8ZGl2IGNsYXNzPSJsaW5oYSI+PGlucHV0IHR5cGU9InRleHQiIGlkPSJub3ZhLXJhaXoiIHBsYWNlaG9sZGVyPSJPdXRyYSBwYXN0YSAoZXguOiBEOlwpIj48YnV0dG9uIGNsYXNzPSJidCIgaWQ9ImFkZC1yYWl6Ij7vvIs8L2J1dHRvbj48L2Rpdj4KICA8YnV0dG9uIGNsYXNzPSJidCBmMiIgaWQ9ImxlciI+8J+UjSBMZXIgZGUgbm92bzwvYnV0dG9uPgo8L3NlY3Rpb24+Cgo8ZGl2IGNsYXNzPSJjeCIgaWQ9InRvcG8iPjxzcGFuIGNsYXNzPSJtdXQiPkxlbmRv4oCmPC9zcGFuPjwvZGl2PgoKPGRpdiBpZD0iY29ycG8iIGhpZGRlbj4KICA8aDI+T25kZSBlc3TDoSBvIGVzcGHDp288L2gyPjxkaXYgY2xhc3M9ImN4IiBpZD0idGlwb3MiPjwvZGl2PgogIDxuYXYgY2xhc3M9ImFiYXMiIGlkPSJhYmFzIj48L25hdj4KICA8c2VjdGlvbiBkYXRhLWFiYT0ic3VnIj48cCBjbGFzcz0ibXV0Ij5Kw6EgbWFyY2Fkb3MgcGFyYSBzYWlyLiBEZXNtYXJxdWUgbyBxdWUgcXVpc2VyIG1hbnRlci48L3A+PGRpdiBjbGFzcz0iY3giIGlkPSJsLXN1ZyI+PC9kaXY+PC9zZWN0aW9uPgogIDxzZWN0aW9uIGRhdGEtYWJhPSJia3AiIGhpZGRlbj48cCBjbGFzcz0ibXV0Ij5CYWNrdXBzIGVuY29udHJhZG9zLCBkbyBtYWlzIHBlc2FkbyBwYXJhIG8gbWFpcyBsZXZlLiA8YnV0dG9uIGNsYXNzPSJidCBwcSIgaWQ9ImJrcC12ZWxob3MiPk1hcmNhciBvcyB2ZWxob3MgKGZpY2EgbyBtYWlzIG5vdm8gZGUgY2FkYSk8L2J1dHRvbj48L3A+PGRpdiBjbGFzcz0iY3giIGlkPSJsLWJrcCI+PC9kaXY+PC9zZWN0aW9uPgogIDxzZWN0aW9uIGRhdGEtYWJhPSJubSIgaGlkZGVuPjxwIGNsYXNzPSJtdXQiPjxiPm5vZGVfbW9kdWxlczwvYj4gZSBjYWNoZXM6IHBhc3RhcyBxdWUgbyBwcsOzcHJpbyBwcm9ncmFtYSBiYWl4YSBkZSBub3ZvIChucG0gaW5zdGFsbCkuIE5hZGEgdmVtIG1hcmNhZG8uIDxidXR0b24gY2xhc3M9ImJ0IHBxIiBpZD0ibm0tdG9kb3MiPk1hcmNhciB0b2RhczwvYnV0dG9uPjwvcD48ZGl2IGNsYXNzPSJjeCIgaWQ9Imwtbm0iPjwvZGl2Pjwvc2VjdGlvbj4KICA8c2VjdGlvbiBkYXRhLWFiYT0ibWFpIiBoaWRkZW4+PHAgY2xhc3M9Im11dCI+T3MgMzAwIG1haW9yZXMgYXJxdWl2b3MuIE5hZGEgdmVtIG1hcmNhZG86IG1hcnF1ZSB2b2PDqi48L3A+PGRpdiBjbGFzcz0iY3giIGlkPSJsLW1haSI+PC9kaXY+PC9zZWN0aW9uPgogIDxzZWN0aW9uIGRhdGEtYWJhPSJwYXMiIGhpZGRlbj48cCBjbGFzcz0ibXV0Ij5Tw7MgcGFyYSB2ZXIgb25kZSBlc3TDoSBvIHBlc28uPC9wPjxkaXYgY2xhc3M9ImN4IiBpZD0ibC1wYXMiPjwvZGl2Pjwvc2VjdGlvbj4KPC9kaXY+CjwvZGl2Pgo8Zm9vdGVyIGlkPSJyb2QiIGhpZGRlbj48ZGl2PjxzcGFuIGlkPSJzZWwiPjwvc3Bhbj48aW5wdXQgdHlwZT0idGV4dCIgaWQ9InBhbCIgcGxhY2Vob2xkZXI9IkFQQUdBUiIgYXV0b2NhcGl0YWxpemU9ImNoYXJhY3RlcnMiIGF1dG9jb21wbGV0ZT0ib2ZmIj48YnV0dG9uIGNsYXNzPSJidCBmIiBpZD0iYXBhZyI+8J+XkSBBcGFnYXI8L2J1dHRvbj48L2Rpdj48L2Zvb3Rlcj4KPHNjcmlwdCBzcmM9ImFwcC5qcyI+PC9zY3JpcHQ+CjwvYm9keT48L2h0bWw+Cg==", "manifest.webmanifest": "eyJuYW1lIjoiRmF4aW5hIFNLIiwic2hvcnRfbmFtZSI6IkZheGluYSIsInN0YXJ0X3VybCI6Ii8iLCJzY29wZSI6Ii8iLCJkaXNwbGF5Ijoic3RhbmRhbG9uZSIsImJhY2tncm91bmRfY29sb3IiOiIjMTUxNzFhIiwidGhlbWVfY29sb3IiOiIjMWQ0ZWQ4IiwiaWNvbnMiOlt7InNyYyI6Imljb25lLnN2ZyIsInNpemVzIjoiYW55IiwidHlwZSI6ImltYWdlL3N2Zyt4bWwiLCJwdXJwb3NlIjoiYW55In1dfQo=", "sw.js": "LyogRmF4aW5hIFNLIOKAlCBzw7MgZ3VhcmRhIGEgdGVsYSBwYXJhIGFicmlyIHLDoXBpZG8gKGNvbW8gYXBwKS4gT3MgZGFkb3MgdsOqbSBzZW1wcmUgZG8gcHJvZ3JhbWEuICovCmNvbnN0IEMgPSAnZmF4aW5hLXNrLTA1LTEyLWEnOwpzZWxmLmFkZEV2ZW50TGlzdGVuZXIoJ2luc3RhbGwnLCAoZSkgPT4geyBlLndhaXRVbnRpbChjYWNoZXMub3BlbihDKS50aGVuKChjKSA9PiBjLmFkZEFsbChbJy8nLCAnL2VzdGlsby5jc3MnLCAnL2FwcC5qcycsICcvaWNvbmUuc3ZnJywgJy9tYW5pZmVzdC53ZWJtYW5pZmVzdCddKSkudGhlbigoKSA9PiBzZWxmLnNraXBXYWl0aW5nKCkpKTsgfSk7CnNlbGYuYWRkRXZlbnRMaXN0ZW5lcignYWN0aXZhdGUnLCAoZSkgPT4geyBlLndhaXRVbnRpbChjYWNoZXMua2V5cygpLnRoZW4oKGtzKSA9PiBQcm9taXNlLmFsbChrcy5maWx0ZXIoKGspID0+IGsgIT09IEMpLm1hcCgoaykgPT4gY2FjaGVzLmRlbGV0ZShrKSkpKS50aGVuKCgpID0+IHNlbGYuY2xpZW50cy5jbGFpbSgpKSk7IH0pOwpzZWxmLmFkZEV2ZW50TGlzdGVuZXIoJ2ZldGNoJywgKGUpID0+IHsKICBjb25zdCB1ID0gbmV3IFVSTChlLnJlcXVlc3QudXJsKTsKICBpZiAoZS5yZXF1ZXN0Lm1ldGhvZCAhPT0gJ0dFVCcgfHwgL15cLyhlc3RhZG98cmVzdWx0YWRvfGluZm8pLy50ZXN0KHUucGF0aG5hbWUpKSByZXR1cm47CiAgZS5yZXNwb25kV2l0aChmZXRjaChlLnJlcXVlc3QpLnRoZW4oKHIpID0+IHsgY29uc3QgY3AgPSByLmNsb25lKCk7IGNhY2hlcy5vcGVuKEMpLnRoZW4oKGMpID0+IGMucHV0KGUucmVxdWVzdCwgY3ApKTsgcmV0dXJuIHI7IH0pLmNhdGNoKCgpID0+IGNhY2hlcy5tYXRjaChlLnJlcXVlc3QpKSk7Cn0pOwo="}

def achar_base():
    for c in (os.environ.get('BASE'), '/storage/emulated/0', os.path.expanduser('~/storage/shared')):
        if c and os.path.isdir(c) and os.access(c, os.R_OK):
            return os.path.realpath(c)
    return None
BASE = achar_base()
PULAR = {'android', 'lost+found', '.git', '$recycle.bin'}
TIPOS = {'videos': 'mp4 mkv 3gp mov avi webm m4v wmv', 'fotos': 'jpg jpeg png webp heic heif gif bmp', 'audios': 'opus mp3 m4a aac ogg wav amr flac',
         'docs': 'pdf doc docx odt xls xlsx ppt pptx txt rtf', 'zips': 'zip rar 7z tar gz apk apks xapk exe msi iso', 'codigo': 'html htm js json css py md ts tsx jsx'}
EXT = {e: k for k, es in TIPOS.items() for e in es.split()}
NOME = {'videos': '🎬 Vídeos', 'fotos': '📷 Fotos', 'audios': '🎙 Áudios', 'docs': '📄 PDFs e documentos', 'zips': '🗜 Zip, instaladores e compactados', 'codigo': '💻 Códigos',
        'inst': '🧩 Instaladores do Claude', 'bkp': '🗄 Backups', 'nm': '📦 node_modules', 'outros': '📦 Outros'}
INST = re.compile(r'^(Instalador-.+?)-(\d[\w-]*?)(?: ?\(\d+\))?\.html?$', re.I)
BKP = re.compile(r'(backup|bkp|c[oó]pia[-_ ]de[-_ ]seguran)|\.bak$', re.I)

E = {'fase': 'parado', 'lidos': 0, 'msg': '', 'res': None, 'raizes': [], 'validos': set(), 'nm': {}}
TRAVA = threading.Lock()

def tipo(nome):
    if INST.match(nome): return 'inst'
    return EXT.get(nome.rsplit('.', 1)[-1].lower(), 'outros') if '.' in nome else 'outros'

def hash_arq(c, inteiro):
    h = hashlib.sha1()
    with open(c, 'rb') as f:
        if inteiro:
            for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
        else:
            h.update(f.read(1 << 20)); f.seek(max(0, os.path.getsize(c) - (1 << 20))); h.update(f.read(1 << 20))
    return h.hexdigest()

def tamanho_pasta(p):
    t = 0
    for r, _, ns in os.walk(p):
        for n in ns:
            try: t += os.lstat(os.path.join(r, n)).st_size
            except OSError: pass
            E['lidos'] += 1
    return t

def examinar(raizes):
    t0 = time.time(); arqs = []; pastas = {}; por_tipo = {}; nm = []
    for raiz in raizes:
        for r, dirs, nomes in os.walk(raiz):
            fica = []
            for d in dirs:
                ld = d.lower(); c = os.path.join(r, d)
                if (ld in PULAR and r == raiz and ld != 'android') or ld == '.git' or d.startswith('.thumbnails'): continue
                if r == os.path.join(raiz, 'Android') and ld in ('data', 'obb'): continue  # o Android não deixa ler
                if ld in ('node_modules', '__pycache__'):
                    n = tamanho_pasta(c)
                    if n:
                        try: m = int(os.stat(c).st_mtime)
                        except OSError: m = 0
                        nm.append({'p': c, 'n': n, 'm': m, 'pasta': True, 'por': 'o Python refaz sozinho' if ld == '__pycache__' else 'o programa baixa de novo (npm install)'})
                        por_tipo['nm'] = por_tipo.get('nm', 0) + n; k = primeiro(raiz, c); pastas[k] = pastas.get(k, 0) + n
                    continue
                fica.append(d)
            dirs[:] = fica
            for n in nomes:
                c = os.path.join(r, n)
                try:
                    st = os.lstat(c)
                    if not os.path.isfile(c) or os.path.islink(c): continue
                except OSError: continue
                t = tipo(n)
                if t != 'inst' and st.st_size >= 100 * 1024 and (BKP.search(n) or BKP.search(os.path.basename(r))): t = 'bkp'
                arqs.append({'p': c, 'n': st.st_size, 'm': int(st.st_mtime), 't': t})
                por_tipo[t] = por_tipo.get(t, 0) + st.st_size
                k = primeiro(raiz, c); pastas[k] = pastas.get(k, 0) + st.st_size
                E['lidos'] = E['lidos'] + 1
    sug = {}
    grupos = {}
    for a in arqs:
        m = INST.match(os.path.basename(a['p']))
        if m: grupos.setdefault(m.group(1).lower(), []).append(a)
    ver = lambda a: INST.match(os.path.basename(a['p'])).group(2).lower()
    for g in grupos.values():
        g.sort(key=lambda a: -a['m']); v = ver(g[0])
        fica = min((a for a in g if ver(a) == v), key=lambda a: ('(' in os.path.basename(a['p']), -a['m']))
        for a in g:
            if a is not fica: sug[a['p']] = ('cópia repetida' if ver(a) == v else 'instalador velho') + ' (fica ' + os.path.basename(fica['p']) + ')'
    E['msg'] = 'procurando cópias iguais…'
    por_tam = {}
    for a in arqs:
        if a['n'] >= 100 * 1024 and a['p'] not in sug: por_tam.setdefault(a['n'], []).append(a)
    for g in por_tam.values():
        if len(g) < 2: continue
        rap = {}
        for a in g:
            try: rap.setdefault(hash_arq(a['p'], False), []).append(a)
            except OSError: pass
        for g2 in rap.values():
            if len(g2) < 2: continue
            cheio = {}
            for a in g2:
                try: cheio.setdefault(hash_arq(a['p'], True), []).append(a)
                except OSError: pass
            for g3 in cheio.values():
                if len(g3) < 2: continue
                g3.sort(key=lambda a: ('WhatsApp' in a['p'], a['p'].count(os.sep), a['m']))
                for a in g3[1:]: sug[a['p']] = 'cópia igual de ' + g3[0]['p']
    gb = {}
    for a in arqs:
        if a['t'] == 'bkp': gb.setdefault(os.path.dirname(a['p']) + '|' + re.sub(r'\d+', '#', os.path.basename(a['p']).lower()), []).append(a)
    backups = []
    for g in gb.values():
        g.sort(key=lambda a: -a['m'])
        for i, a in enumerate(g): backups.append(dict(a, velho=i > 0))
    backups.sort(key=lambda a: -a['n'])
    por = {a['p']: a for a in arqs}
    sugeridos = [{'p': p, 'n': por[p]['n'], 'm': por[p]['m'], 'por': r} for p, r in sorted(sug.items())]
    maiores = sorted(arqs, key=lambda a: -a['n'])[:300]
    try: s = os.statvfs(raizes[0]); livre, total = s.f_bavail * s.f_frsize, s.f_blocks * s.f_frsize
    except (OSError, IndexError): livre = total = 0
    nm.sort(key=lambda a: -a['n'])
    res = {'raizes': raizes, 'n': len(arqs), 'livre': livre, 'total': total, 'seg': round(time.time() - t0),
           'tipos': sorted(([NOME.get(k, k), v] for k, v in por_tipo.items()), key=lambda x: -x[1]),
           'pastas': sorted(pastas.items(), key=lambda x: -x[1])[:40], 'sugeridos': sugeridos, 'backups': backups[:400], 'nm': nm,
           'maiores': [{k: a[k] for k in ('p', 'n', 'm')} for a in maiores]}
    validos = {a['p'] for l in (sugeridos, res['backups'], nm, res['maiores']) for a in l}
    return res, validos, {a['p']: a['n'] for a in nm}

def primeiro(raiz, c):
    rel = os.path.relpath(c, raiz).split(os.sep)
    return raiz if len(rel) <= 1 else os.path.join(raiz, rel[0])

def rodar(raizes):
    with TRAVA:
        E.update(fase='lendo', lidos=0, msg='lendo…', res=None, raizes=raizes)
        try: E['res'], E['validos'], E['nm'] = examinar(raizes); E['fase'] = 'pronto'; E['msg'] = ''
        except Exception as e: E['fase'] = 'erro'; E['msg'] = str(e)

def apagar(lista):
    ok, falhou, liberou = 0, [], 0
    for p in lista:
        if p not in E['validos']: falhou.append(p); continue
        try:
            if p in E['nm']: shutil.rmtree(p); liberou += E['nm'][p]
            elif os.path.isfile(p) and not os.path.islink(p): liberou += os.path.getsize(p); os.remove(p)
            else: falhou.append(p); continue
            ok += 1
        except OSError: falhou.append(p)
    return {'apagados': ok, 'falhou': falhou, 'liberou': liberou}

TIPO_ARQ = {'.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml', '.webmanifest': 'application/manifest+json'}

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def mandar(self, cod, corpo, tipo):
        self.send_response(cod); self.send_header('Content-Type', tipo + '; charset=utf-8'); self.send_header('Cache-Control', 'no-store'); self.end_headers(); self.wfile.write(corpo)
    def json(self, obj): self.mandar(200, json.dumps(obj).encode('utf-8'), 'application/json')
    def do_GET(self):
        p = self.path.split('?')[0]
        if p == '/info': return self.json({'sistema': 'celular', 'raizes': [BASE], 'escolhidas': E['raizes'] or [BASE]})
        if p == '/estado': return self.json({'fase': E['fase'], 'lidos': E['lidos'], 'msg': E['msg'], 'tem': E['res'] is not None})
        if p == '/resultado': return self.json(E['res'] or {})
        nome = 'index.html' if p == '/' else p.lstrip('/')
        if nome in WEB: return self.mandar(200, base64.b64decode(WEB[nome]), TIPO_ARQ.get(os.path.splitext(nome)[1], 'application/octet-stream'))
        self.mandar(404, b'{}', 'application/json')
    def do_POST(self):
        if self.headers.get('Origin') not in (None, 'http://127.0.0.1:%d' % PORTA, 'http://localhost:%d' % PORTA): return self.mandar(403, b'{}', 'application/json')
        n = int(self.headers.get('Content-Length') or 0)
        try: d = json.loads(self.rfile.read(n) or b'{}')
        except ValueError: d = {}
        if self.path == '/examinar':
            rz = [os.path.realpath(x) for x in (d.get('raizes') or []) if os.path.isdir(x)] or [BASE]
            if E['fase'] != 'lendo': threading.Thread(target=rodar, args=(rz,), daemon=True).start()
            return self.json({'ok': True})
        if self.path == '/apagar':
            if str(d.get('palavra', '')).strip().upper() != 'APAGAR': return self.json({'erro': 'Escreva APAGAR para confirmar.'})
            r = apagar(d.get('lista') or []); rz = E['raizes'] or [BASE]; E['fase'] = 'lendo'
            threading.Thread(target=rodar, args=(rz,), daemon=True).start(); return self.json(r)
        self.mandar(404, b'{}', 'application/json')

def main():
    if not BASE:
        print('\n⚠ Não consegui ler o armazenamento do celular.\n   Rode primeiro:  termux-setup-storage   (e aceite a permissão), depois rode de novo.\n'); sys.exit(1)
    try: srv = ThreadingHTTPServer(('127.0.0.1', PORTA), H)
    except OSError: print('A Faxina SK já está ligada. Abra: http://127.0.0.1:%d' % PORTA); return
    print('\n🧹 FAXINA SK — celular · lendo: ' + BASE)
    print('   Abra no navegador:  http://127.0.0.1:%d   (dá para instalar como app: ⋮ → Instalar)' % PORTA)
    print('   Nada é apagado sem você escrever APAGAR. Para fechar: Ctrl+C\n')
    threading.Thread(target=rodar, args=([BASE],), daemon=True).start()
    try: srv.serve_forever()
    except KeyboardInterrupt: print('\nFechado.')

if __name__ == '__main__':
    main()
