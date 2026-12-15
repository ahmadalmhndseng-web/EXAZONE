import certifi; certifi.where=lambda: "/root/.ccr/ca-bundle.crt"
import asyncio, edge_tts, sys
L = {
 "vo1": ("كل ليلة نفس القصة، ماما تسأل شنو نتعشى، بابا يريد شي رخيص، وكل واحد يريد شي!", "+12%"),
 "vo2": ("بس هسه أكو طلباتي! كل واحد يختار اللي يريده، خصم يوصل خمسين بالمية، وبدون اشتراك!", "+12%"),
 "vo3": ("تطلب بضغطة، ويوصلك لباب البيت.", "+5%"),
 "vo4": ("طلباتي، كل طلباتكم بمكان واحد!", "+8%"),
}
async def m():
    for k,(t,r) in L.items():
        await edge_tts.Communicate(t, "ar-IQ-BasselNeural", rate=r, pitch="+2Hz").save(k+".mp3")
asyncio.run(m())
