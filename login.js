let uname = document.querySelector("#Uname");
let pass = document.querySelector("#pass");
let btn = document.querySelector(".login");
// removes existing message

btn.addEventListener("click",function(event){
    event.preventDefault();
    let oldMessage = document.querySelector(".form p");
    if (oldMessage) oldMessage.remove();  
    let name = uname.value;
    let pas = pass.value;
    let form = document.querySelector(".form");
    let p = document.createElement("p");
    if((name == "Abhinav" )&& (pas == "Abhi@546871")){
        p.innerText = "Login Successful";
        p.style.color = "green";
        setTimeout(() => {
            window.location.href = "http://127.0.0.1:5000/home";  // or "/" if using Flask
        }, 1000);
    }
    else{
        p.innerText = "Login Unsuccessful";
        p.style.color = "red";
    }
    form.appendChild(p);
});