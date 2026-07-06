using Lombok.NET;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Reffin.Models;
using Reffin.Service;

namespace Reffin.Controllers
{
    [ApiController]
    [Route("[controller]")]
    public class UserController : Controller
    {
        private readonly IUserService _userService;

        public UserController(IUserService userService)
        {
            _userService = userService;
        }

        [HttpGet]
        [Route("all")]
        public async Task<IActionResult> GetAll()
        {
            return Ok(await _userService.GetAllUsersAsync());
        }

        [HttpGet]
        public async Task<IActionResult> GetUser([FromQuery] Guid userId)
        {
            var user = await _userService.GetUserByIdAsync(userId);
            if (user == null)
            {
                return NotFound();
            }
            return Ok(user);
        }

        [HttpPost]
        public async Task<IActionResult> CreateUser([FromBody] UserRequest user)
        {
            User userEntity = Reffin.Models.User.of(user);
            var createdUser = await _userService.CreateUserAsync(userEntity);
            return Ok(createdUser);
        }

        [HttpPut("{userId}")]
        public async Task<IActionResult> UpdateUser([FromRoute] Guid userId, [FromBody] UserRequest userRequest)
        {
            var userExists = await _userService.UserExistsAsync(userId);
            if (!userExists)
            {
                return NotFound();
            }

            User user = Reffin.Models.User.of(userRequest);
            user.UserId = userId;  

            var updatedUser = await _userService.UpdateUserAsync(user);
            return Ok(updatedUser);
        }

        [HttpDelete]
        public async Task<IActionResult> DeleteUser([FromQuery] Guid userId)
        {
            var userExists = await _userService.UserExistsAsync(userId);
            if (!userExists)
            {
                return NotFound();
            }
            await _userService.DeleteUserAsync(userId);
            return NoContent();
        }

    }
}
