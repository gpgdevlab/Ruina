//! O que cada povo diz. As histórias se contradizem de propósito, dentro do mesmo povo e de um povo para o outro: ninguém mente, e
//! ninguém sabe. O teste no fim garante que nenhuma entrega o que o jogo não conta.
use crate::andar::Papel;

/// Do que se está falando.
#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Sobre {
    /// você bateu em um deles
    Bateu,
    /// você bateu na imagem deles
    NaImagem,
    /// estragou o que eles guardam: planta em Selvara, água em Ossara, luz em Nocthera, qualquer coisa na Ruína
    Estragou,
    Fogo,
    Apagou,
    Levou,
    Carinho,
    /// cuidou do que é deles
    Cuidou,
    /// mexeu com um avô de sal, ou derrubou um Repetido
    NoAvo,
    /// a imagem deles não caiu da primeira vez, ou voltou atrás
    Segurou,
    Briga,
    Medo,
    /// a imagem deles caiu
    Caiu,
    Avisa,
    Crianca,
    Amigo,
    Fechado,
    Estranho,
}

pub fn frases(povo: usize, s: Sobre) -> &'static [&'static str] {
    use Sobre::*;
    if povo == 5 {
        return match s {
            Bateu => &["Do meu lado, não!", "Aqui! Do lado de cá!", "Isso não leva a lugar nenhum!"],
            NaImagem => &["Não tem nada aí para bater.", "Larga isso!"],
            Estragou => &["Isso estava no mapa.", "Agora vou ter que medir de novo."],
            Fogo => &["Mapa queima, sabia?", "Cuidado com isso."],
            Apagou => &["Apagou. Está bem.", "Boa. O papel agradece."],
            Levou => &["Isso é da viagem.", "Larga isso.", "Estava contado para a volta."],
            Carinho => &["Ele não vai com qualquer um.", "Esse aí já deu a volta em tudo."],
            Cuidou => &["Viu? Do outro lado é igual.", "Entrou por um, saiu por outro. É assim.", "Quem atravessa é de casa."],
            NoAvo => &["Esse guardava o quê?", "Um a menos no meio da passagem.", "Eles eram a ponte. Agora são o entulho."],
            Segurou => &["Reto, sempre reto. Coitado.", "Parede eles não desenharam.", "Isso não estava no mapa dele."],
            Briga => &["Chega!", "Daqui você não passa.", "Pelos Três Arcos!", "Eu avisei."],
            Medo => &["Não, não, não.", "Me deixa!", "Cadê a saída? Cadê a saída?"],
            Caiu => &["Pode ir.", "Está aberto."],
            Avisa => &["Dá a volta.", "Mais um passo e eu fecho.", "Última vez que eu falo."],
            Crianca => &["Oi.", "Você veio de que lado?", "Aposto que eu chego antes!"],
            Amigo => &["Senta. Quer ver o mapa?", "Pode passar.", "Boa viagem. Manda dizer como é."],
            Fechado => &["Estou de olho.", "Já vai? Por onde?", "Por aí não tem saída."],
            Estranho => &["Você está indo ou voltando?", "Não é daqui, é? Ninguém é.", "Sai do meio da passagem."],
        };
    }
    if povo == 4 {
        return match s {
            Bateu => &["Alguém! Alguém!", "Para com isso!", "Eu ainda estou aqui!"],
            NaImagem => &["Larga ela!", "Já falta tanto nela!", "Não tira mais nada!"],
            Estragou => &["Era a prova de que teve alguém.", "Mais uma coisa que não tem.", "Alguém usava isso."],
            Fogo => &["Cinza também é pó.", "Cuidado. O que queima não volta."],
            Apagou => &["Apagou. Está bem.", "Ficou a mancha. Bom."],
            Levou => &["Deixa. É a única.", "Isso é de alguém.", "Larga isso."],
            Carinho => &["Ele não vai com qualquer um.", "Ele sabe quem é você. Que sorte."],
            Cuidou => &["Deixou uma coisa. Então passou.", "Boa mão, a sua."],
            NoAvo => &["Esse era quem?", "Um a menos. De quantos?", "Agora acabou de sumir."],
            Segurou => &["Tem mais de uma? Sempre teve?", "Olha a sombra. Olha a sombra!", "Qual é ela?"],
            Briga => &["Chega!", "Quem é você?", "Pelo Vazio!", "Eu avisei. Avisei?"],
            Medo => &["Não, não, não.", "Me deixa!", "Finge que eu não estou!"],
            Caiu => &["Ficou o lugar dela.", "Varre. Guarda num pote.", "Pode descer. Ninguém vai saber."],
            Avisa => &["Sai de perto dela.", "Mais um passo e eu não te conheço.", "Última vez que eu falo."],
            Crianca => &["Oi.", "Quem é você? E eu?", "Fecha o olho!"],
            Amigo => &["Senta. Como é que te chamam?", "Pode passar.", "Volta logo. Logo mesmo."],
            Fechado => &["Estou de olho.", "Já vai?", "Não leva nada."],
            Estranho => &["A gente se conhece?", "Não é daqui, é?", "Você tem nome? Ainda?"],
        };
    }
    if povo == 3 {
        return match s {
            Bateu => &["Eu disse que ia doer!", "Aqui! É agora!", "Era hoje, então!"],
            NaImagem => &["Larga ela!", "Ela já viu isso!", "Não adianta. Ela sabe o próximo."],
            Estragou => &["Acende isso.", "Quem vem atrás vai vir no escuro.", "Estava acesa desde antes de mim."],
            Fogo => &["Isso é para o pavio, não para o chão.", "Cuidado com essa mão."],
            Apagou => &["Apagou. Está bem.", "Menos uma coisa para acontecer."],
            Levou => &["Eu ia te dar isso amanhã.", "Isso é nosso.", "Larga isso."],
            Carinho => &["Ele já gostava de você.", "Gostou de você."],
            Cuidou => &["Agora sabem que você passou.", "Boa mão para pavio.", "Assim. Bem no meio do pavio."],
            NoAvo => &["Esse gesto era seu. Agora é dele.", "Levanta outro. Sempre levanta.", "Viu? Aprendeu com você."],
            Segurou => &["Voltou. Ela sempre volta um pouco.", "De novo. Eu disse de novo.", "Esse pedaço eu já vi."],
            Briga => &["Chega!", "É agora, então.", "Pela Ampulheta!", "Eu pedi desculpa antes."],
            Medo => &["Não, não, não.", "Me deixa!", "Não era hoje!"],
            Caiu => &["O grão caiu.", "Então era hoje.", "Pode descer. Você já desceu."],
            Avisa => &["Sai de perto dela.", "Eu sei como isso termina. Sai.", "Última vez que eu falo."],
            Crianca => &["Oi de novo.", "Você demorou.", "É você! Da semana que vem!"],
            Amigo => &["Senta. A sopa era para você mesmo.", "Pode passar.", "Leva luz."],
            Fechado => &["Estou de olho.", "Já vai? Vai.", "Eu sei o que você ia fazer."],
            Estranho => &["Você chegou cedo.", "As suas pegadas já estavam aqui.", "Não apaga nada."],
        };
    }
    if povo == 2 {
        return match s {
            Bateu => &["Aqui! Aqui!", "Eu tenho nome!", "Para com isso!"],
            NaImagem => &["Larga ela!", "Tem pedido meu aí dentro!", "Ela não fez nada para você!"],
            Estragou => &["Isso era água de beber.", "Um dia inteiro. No chão.", "Tem criança com sede."],
            Fogo => &["Cuidado com isso.", "Pedra não queima. Gente, sim."],
            Apagou => &["Gastou água nisso?", "Apagou. Está bem."],
            Levou => &["Isso é contado.", "Falta um, então.", "Larga isso."],
            Carinho => &["Ele não vai com qualquer um.", "Gostou de você."],
            Cuidou => &["Você escuta. Que bom.", "Senta mais perto.", "Ninguém de fora pergunta isso."],
            NoAvo => &["É o meu avô!", "Ele estava quieto!", "Deixa os velhos em paz!"],
            Segurou => &["Ela ficou. Ela sempre fica.", "Eu falei. Eu falei!", "Alguém pediu isso para ela."],
            Briga => &["Chega!", "Você corre demais.", "Pelo Sal!", "Eu avisei."],
            Medo => &["Não, não, não.", "Me deixa!", "Socorro!"],
            Caiu => &["Guarda os pedaços. Guarda todos.", "Aguentou o que deu.", "Pode descer. Devagar."],
            Avisa => &["Sai de perto dela.", "Devagar. Ainda dá.", "Última vez que eu falo."],
            Crianca => &["Oi.", "Você tem água?", "Quer ver o meu lugar?"],
            Amigo => &["Senta. Tem um gole.", "Pode passar.", "Volta. Se der, volta."],
            Fechado => &["Estou de olho.", "Já vai?", "Aqui não se corre."],
            Estranho => &["De quem você é neto?", "Não é daqui, é?", "Anda devagar perto dos velhos."],
        };
    }
    match s {
        Bateu => &["Aqui! Aqui!", "Para com isso!", "Veio para machucar!"],
        NaImagem => &["Larga ela!", "Ela não fez nada para você!", "Não encosta nela!"],
        Estragou => &["Isso estava vivo.", "Você tem ideia de quanto tempo isso leva?", "Por quê?"],
        Fogo => &["Fogo! Fogo!", "Apaga isso!", "Fogo aqui, não!"],
        Apagou => &["Boa.", "Você apagou."],
        Levou => &["Isso é nosso.", "Larga isso.", "Tem gente que ia comer."],
        Carinho => &["Ele não vai com qualquer um.", "Gostou de você."],
        Cuidou | NoAvo | Segurou => &["Boa mão, a sua.", "Ela viu isso.", "Estava com sede."],
        Briga => &["Chega!", "Você não é daqui.", "Pela Mãe!", "Eu avisei."],
        Medo => &["Não, não, não.", "Me deixa!", "Socorro!"],
        Caiu => &["Cresce de novo. Sempre cresceu.", "Deixa. Ela sabe voltar.", "Pode descer. Ninguém mais segura a porta."],
        Avisa => &["Sai de perto dela.", "Volta. Ainda dá.", "Última vez que eu falo."],
        Crianca => &["Oi.", "Você brilha no escuro?", "Vem ver o meu dente."],
        Amigo => &["Senta. Tem caldo.", "Pode passar.", "Se for descer, desce seco."],
        Fechado => &["Estou de olho.", "Já vai?", "Não encosta em nada."],
        Estranho => &["De que porta você veio?", "Não é daqui, é?", "Anda pelo meio. Na beira tem broto."],
    }
}

/// Coisas que ele conta, na ordem. Um diz o contrário do outro, e nenhum está mentindo.
/// `{baixo}` vira o nome do lugar para onde a descida deste andar leva: em Nocthera, quem adivinha acerta.
pub fn historias(povo: usize, p: Papel) -> &'static [&'static str] {
    match (povo, p) {
        (5, Papel::Jardineiro) => &[
            "Este corredor tinha onze passos. Hoje deu nove. Eu anoto.",
            "O mapa mostra uma ponte aqui. Todo dia alguém atravessa.",
            "Eles só sabem andar reto. Fica na frente de uma parede e sai da frente.",
            "Embarcaram a gente para mostrar a rota. Ninguém perguntou de volta para onde.",
        ],
        (5, Papel::Vigia) => &[
            "Entra num arco e sai no outro. O que tem no meio? Não tem meio.",
            "Não joga nada neles. Volta. O segundo já não volta.",
            "O que eu guardo? O lugar. O lugar está ali, não está?",
            "Atrás da parede tem gente que não se conhece. A gente deixa recado.",
        ],
        (5, Papel::Reza) => &[
            "Nunca teve nada em cima. Fizeram só a base, de propósito.",
            "Teve, sim. Tiraram na véspera de embarcar. Meu avô ajudou a carregar.",
            "Eu deixei um pão ali uma vez. No outro dia não tinha pão.",
            "As outras cinco têm rosto. É mais fácil pedir para quem tem rosto.",
        ],
        (5, Papel::Crianca) => &[
            "Joguei uma pedra no arco. Ela ainda não me achou.",
            "Se eu correr bem depressa eu me vejo de costas.",
            "Reguei esse aí. Vai dar um planeta azul.",
            "Do outro lado é sempre de manhã. Mas só no terceiro.",
        ],
        (4, Papel::Jardineiro) => &[
            "Varro todo dia. Todo dia tem pegada nova. Ninguém passou.",
            "Se ele sumir, olha para o chão. O pó não mente. Quase.",
            "Quebra nada não. É assim que a gente sabe que teve alguém.",
            "Embarcaram a gente por um motivo. Era um motivo bom.",
        ],
        (4, Papel::Vigia) => &[
            "Eu guardo esta porta. O que tinha atrás, levaram.",
            "Eles só correm quando ninguém olha.",
            "Molha um deles, suja um deles. O que tem mancha não some.",
            "Somos doze aqui. Ontem também éramos doze. Conta de novo.",
        ],
        (4, Papel::Reza) => &[
            "O círculo dela não fecha. Se fechasse, a gente ficava do lado de fora.",
            "A gente reza sem dizer o nome. Assim ela não erra de pessoa.",
            "Minha avó era alta. É isso. Ela era alta.",
            "No fundo tem seis lugares e cinco donas. Aqui ninguém estranha.",
        ],
        (4, Papel::Crianca) => &[
            "Me empresta um nome? Eu devolvo.",
            "Eu tinha um irmão. Ou era eu.",
            "Desenhei a minha mãe. Falta a cabeça.",
            "Fecha o olho. Viu? Eu também sumi.",
        ],
        (3, Papel::Jardineiro) => &[
            "Acesa: alguém passou. Apagada: alguém vai passar.",
            "Na luz, o golpe deles fica parado no ar. No escuro, não sobra nada.",
            "Lá em casa não tinha sol. Tinha isto. Então a gente trouxe isto.",
            "Embarcaram a gente para um enterro. O morto ainda não chegou.",
        ],
        (3, Papel::Vigia) => &[
            "{baixo}. É onde você está amanhã.",
            "Não bate na frente deles. Eles devolvem, um por um.",
            "Desculpa pelo que eu faço mais tarde.",
            "Atrás da parede tem gente que só bebe um gole por dia. Ou vai ter.",
        ],
        (3, Papel::Reza) => &[
            "O grão cai hoje. A gente diz isso todo dia.",
            "Pedi para ela contar como acaba. Ela contou como começa.",
            "Viraram ela de cabeça para baixo uma vez. A areia ficou onde estava.",
            "São seis badaladas. A última a gente espera em pé.",
        ],
        (3, Papel::Crianca) => &[
            "Eu já brinquei com você. Foi semana que vem.",
            "Faz uma coisa engraçada na frente dele. Ele faz também!",
            "Minha irmã nasce amanhã. Ela é mais velha que eu.",
            "A lua daqui está quebrada? A de lá também.",
        ],
        (2, Papel::Jardineiro) => &[
            "Um gole de manhã, um de noite. O resto é dos velhos.",
            "Meu avô é aquele do meio. A gente fala com ele todo dia.",
            "Embarcaram a gente para vender sal. Minha tia diz que era para rezar.",
            "Perto deles a gente anda. Quem corre está fugindo de alguma coisa.",
        ],
        (2, Papel::Vigia) => &[
            "Aureth, Duram. É a mesma. Só muda a idade de quem chama.",
            "Bate neles depressa e eles devolvem. Espera, e eles abrem.",
            "Atrás da parede tem gente que planta. Planta! Com água!",
            "Ela já caiu uma vez. Ficou de pé assim mesmo.",
        ],
        (2, Papel::Reza) => &[
            "Minha mãe pediu para o pai voltar. A mãe dela pediu a mesma coisa.",
            "Duram segura quem fica. Aureth segura quem volta. Lá em casa era assim.",
            "O sal guarda a forma. A voz, não.",
            "São seis lugares na parede do fundo. A gente espana os seis.",
        ],
        (2, Papel::Crianca) => &[
            "Quando eu crescer vou ficar ali. Já escolhi o lugar.",
            "Lambe a parede. É boa.",
            "O mar foi ali e já volta. Faz tempo.",
            "Não pode chorar em cima do vovô. Faz buraco.",
        ],
        (_, Papel::Jardineiro) => &[
            "Cuidado onde pisa. Isso aí demorou três avós para crescer.",
            "A gente embarcou para levar ela. Levar para onde, cada um conta de um jeito.",
            "Iam derreter a nossa junto com as outras. Por isso ninguém daqui desceu.",
            "Lá no fundo tem um lugar vazio, com a base já pronta. Para quem, eu não sei.",
        ],
        (_, Papel::Vigia) => &[
            "Fogo aqui, não. É a única regra.",
            "Meu avô dizia que era uma guerra. Minha avó, que era um casamento.",
            "Do outro lado da parede tem gente que fala com o ferro. A gente bate, eles batem de volta.",
            "Ela não dorme. Se for lá, vai devagar.",
        ],
        (_, Papel::Reza) => &[
            "Pedi chuva. Choveu do cano.",
            "Ela muda de rosto quando ninguém olha. O de ontem era mais novo.",
            "São seis raízes. Cinco a gente sabe para onde vão.",
            "Mais para baixo tem quem só coma sal. Eu não julgo.",
        ],
        (_, Papel::Crianca) => &[
            "Plantei um dente. Pedi um irmão.",
            "O que tem lá fora? É maior que aqui?",
            "Quem fica parado muito tempo vira raiz. Eu já vi.",
            "O navio ainda está andando. É só encostar o ouvido no chão.",
        ],
    }
}

#[cfg(test)]
mod testes {
    use super::*;

    #[test]
    fn cada_um_tem_historia_e_nenhuma_entrega_o_segredo() {
        let limpa = |f: &str| {
            let f = f.to_lowercase();
            assert!(!["esqueci", "não lembro"].iter().any(|x| f.contains(x)), "{f}");
            assert!(!f.split(|c: char| !c.is_alphabetic()).any(|x| ["caminho", "orynd", "eco", "ecos"].contains(&x)), "{f}");
            assert!(f.chars().count() <= 95, "não cabe no balão: {f}");
        };
        for povo in [1, 2, 3, 4, 5] {
            for p in [Papel::Vigia, Papel::Jardineiro, Papel::Reza, Papel::Crianca] {
                assert!(historias(povo, p).len() >= 4);
                historias(povo, p).iter().for_each(|f| limpa(f));
            }
            use Sobre::*;
            for s in [Bateu, NaImagem, Estragou, Fogo, Apagou, Levou, Carinho, Cuidou, NoAvo, Segurou, Briga, Medo, Caiu, Avisa, Crianca, Amigo, Fechado, Estranho] {
                assert!(!frases(povo, s).is_empty());
                frases(povo, s).iter().for_each(|f| limpa(f));
            }
        }
    }

    /// Os dois nomes do Eco de Ossara existem de propósito, e quem os usa não vê problema nisso.
    #[test]
    fn ossara_usa_os_dois_nomes() {
        let tudo: String = [Papel::Vigia, Papel::Reza].iter().flat_map(|p| historias(2, *p)).copied().collect();
        assert!(tudo.contains("Aureth") && tudo.contains("Duram"));
    }
}
