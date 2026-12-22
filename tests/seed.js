(()=>{const c=cfg();c.nome='Kauane Dias';c.prof='Psicóloga';c.crp='04/12345';c.clinica='ABA Intervenções';saveCfg();
const P=['Lucas Prado','Ana Clara Souza','Bernardo Lima','Maria Eduarda dos Santos Oliveira Ferreira','Davi Martins'];
P.forEach((n,i)=>put({id:'sp'+i,type:'patient',nome:n,nasc:'2019-0'+(i+1)+'-10',conv:['Unimed','Particular'][i%2],cart:'1234',respl:'Responsável '+i,tel:'3499111222'+i,dxTipo:i%2?'fech':'hip',dxList:['Transtorno do Espectro Autista (TEA)','Seletividade Alimentar'].slice(0,1+i%2),med:'Dr. Paulo',at:'Ana Paula',ativo:true}));
put({id:'at1',type:'at',nome:'Ana Paula',email:'a@x.com'});
const t=todayS();
put({id:'ev1',type:'event',kind:'supervisao',patient:'sp0',title:'Supervisão – Lucas Prado',date:t,start:'09:00',end:'10:00',rep:'weekly',ats:['at1'],place:'Sala 2'});
put({id:'ev2',type:'event',kind:'reuniao',title:'Reunião de equipe com um título bem comprido para testar quebra de linha',date:t,start:'14:00',end:'15:00',rep:'none'});
put({id:'ev3',type:'event',kind:'atendimento',patient:'sp1',title:'Atendimento – Ana Clara Souza',date:t.slice(0,8)+'01',start:'10:00',end:'11:00',rep:'weekly',st:{[t.slice(0,8)+'01']:'realizado'}});
put({id:'tk1',type:'task',title:'Revisar PTI do Lucas',area:'clinica',due:t,prio:'alta',done:false});
put({id:'tk2',type:'task',title:'Ler artigo sobre reforçamento',area:'estudo',done:true});
put({id:'rp1',type:'report',tpl:'anamnese',title:'Anamnese – Lucas Prado',patient:'sp0',meta:{cod:'Lucas Prado'},secs:[{id:'s1',title:'Queixa',html:'<p>Texto de exemplo.</p>'}]});
put({id:'sv1',type:'superv',patient:'sp0',pname:'Lucas Prado',date:t,mod:'direta',at:'Ana Paula',prog:'<p>Mando</p>',ori:'<p>Reforçar</p>',obs:''});
put({id:'sb1',type:'subject',name:'ABA',color:'#7C3AED'});
put({id:'mt1',type:'material',kind:'link',url:'https://drive.google.com/x',title:'Apostila',subject:'sb1',status:'estudando',progress:.4});
put({id:'nt1',type:'note',title:'Notas da aula',html:'<p>Oi</p>',subject:'sb1'});
render()})()
