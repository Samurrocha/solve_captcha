import asyncio
from playwright.async_api import async_playwright
import random
import os

## async def simulate_human_mouse(page):
#     """Simula movimentos de mouse realistas."""
#     for _ in range(random.randint(2, 5)):
#         x = random.randint(100, 800)
#         y = random.randint(100, 600)
#         await page.mouse.move(x, y, steps=random.randint(10, 20))
#         await page.wait_for_timeout(random.uniform(200, 800))

## async def simulate_human_scroll(page):
#     """Simula rolagem de página como um humano."""
#     for _ in range(random.randint(1, 3)):
#         await page.evaluate("window.scrollBy(0, window.innerHeight / 2)")
#         await page.wait_for_timeout(random.uniform(500, 1500))
#     await page.evaluate("window.scrollTo(0, 0)")
#     await page.wait_for_timeout(random.uniform(300, 1000))

## async def simulate_neutral_click(page):
#     """Simula um clique neutro fora do captcha."""
#     await page.mouse.click(random.randint(50, 200), random.randint(50, 200))
#     await page.wait_for_timeout(random.uniform(400, 1200))
    

async def solve_hcaptcha(page, iframe, checkbox_selector,):
    """Tenta resolver o hCaptcha clicando na checkbox."""

    iframe = page.frame_locator('iframe[title="Widget contendo caixa de seleção para desafio de segurança hCaptcha"]')
    
    # Localiza a checkbox dentro do iframe
    checkbox = iframe.locator(checkbox_selector)
    # Verifica se a checkbox está visível
    if await checkbox.is_visible():
        print("Checkbox encontrada e visível.")
        # Verifica se está marcada
        if (await checkbox.is_checked()):
            print("Checkbox já está marcada. hCaptcha possivelmente resolvido.")
            return
        box = await checkbox.bounding_box()
        if box:
            x = box['x'] + box['width'] / 2 + random.uniform(-10, 10)
            y = box['y'] + box['height'] / 2 + random.uniform(-10, 10)
            await page.mouse.move(x, y, steps=random.randint(10, 20))
            await page.wait_for_timeout(random.uniform(300, 800))
            await checkbox.click()
            print("Checkbox clicada com sucesso.")
        else:
            print("Erro: Não foi possível obter as coordenadas da checkbox.")
            raise Exception("Falha ao obter bounding box da checkbox")
    else:
        print("Erro: Checkbox não encontrada ou não visível.")
        raise Exception("Falha ao localizar a checkbox do hCaptcha")
    # Aguarda o processamento do hCaptcha
    print("Aguardando validação do hCaptcha...")
    await page.wait_for_timeout(5000)
    
    
async def download_file(page, path): 
    try:
        async with page.expect_download() as download_info:
            await page.click("#botaoDownload")

        download = await asyncio.wait_for(download_info.value, timeout=10)

        # Obter o nome original sugerido pelo site
        nome_arquivo = download.suggested_filename
        
        caminho = path+nome_arquivo

        await download.save_as(caminho)
        
        return f"{nome_arquivo} baixado com sucesso."
    
    except asyncio.TimeoutError:
        print("Tempo limite atingido. Nenhum download detectado.")
    
    except Exception as e:
        print(f"Erro ao baixar o arquivo: {e}")
    
    
    
async def list_download_files(page, select_selector, iframe_selector):
    """Lista todas as opções de um elemento <select>."""
    print("percorrendo as opções do select para download...")
    
    try:
        # Espera o elemento estar visível no DOM
        print("Aguardando o elemento selectUF aparecer...")
        await page.wait_for_selector(select_selector, timeout=2000)
        
        # Aguarda a atualização do PrimeFaces (ajuste o tempo se necessário)
        await page.wait_for_timeout(1000)
        
        if await page.is_visible(select_selector):
            # Lista todas as opções e conta o número de opções
            options = await page.evaluate("""
            (selector) => {
                const select = document.querySelector(selector);
                return Array.from(select.options).map(option => ({
                    text: option.textContent,
                    value: option.value,
                    index: option.index
                }));
                }
            """, select_selector)
            
            num_options = len(options)

            print(f"começando a percorrer as {num_options} UFs encontradas para download dos arquivos...")
            for i in range(1,num_options):
                
                print("resolvendo o hCaptcha antes do download...")
                await solve_hcaptcha(page=page, iframe=iframe_selector, checkbox_selector="#checkbox")
                await page.wait_for_timeout(2000)
                
                print(f"Selecionando a opção {options[i]['text']} para download...")
                await page.select_option(select_selector, index=i)
                await page.wait_for_timeout(2000)
        
                print("Iniciando o download do arquivo...")
                download_result = await download_file(page, "")
                print(download_result)
                await page.reload()
                print("Página recarregada para próxima iteração.")
                await page.wait_for_timeout(4000)
                
                
        else:
            print(f"Erro: Elemento <select> com seletor {select_selector} não encontrado ou não visível.")
            return []
    except Exception as e:
        print(f"Erro ao listar opções do <select>: {e}")
        return []

async def main():
    async with async_playwright() as p:
        # Configura o navegador com propriedades realistas
        browser = await p.chromium.launch(headless=False, args=[
            '--disable-blink-features=AutomationControlled',
            '--start-maximized'
        ])
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36",
            viewport={"width": 1920, "height": 1080},
            java_script_enabled=True,
            ignore_https_errors=False
        )

        await context.add_init_script(script="""Object.defineProperty(navigator, 'webdriver', {get: () => undefined})""")
        page = await context.new_page()

        try:
            # URL do site com o hCaptcha
            url = ""
            print(f"Acessando {url}...")
            await page.goto(url, wait_until="domcontentloaded")
            await page.wait_for_timeout(random.uniform(2000, 4000))

            # Simula interações humanas iniciais
            print("Simulando interações humanas...")
            #await simulate_human_scroll(page)
            #await simulate_neutral_click(page)
            #await simulate_human_mouse(page)


            # Localiza o iframe específico da checkbox do hCaptcha
            iframe = page.frame_locator('iframe[title="Widget contendo caixa de seleção para desafio de segurança hCaptcha"]')
            
            # Lista as opções de UFs para download dos arquivos
            select_selector = "#selectUf" # Id do select de UFs
            await list_download_files(page=page, select_selector=select_selector, iframe_selector=iframe)
            print("download de arquivos concluídos.")
            
            
        except Exception as e:
            print(f"Erro geral: {e}")

        finally:
            await page.wait_for_timeout(2000)
            await browser.close()

# Executa o código assíncrono
if __name__ == "__main__":
    asyncio.run(main())